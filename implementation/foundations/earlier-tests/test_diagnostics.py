"""Study 02 outage and repair controls. No account, transport or live model."""
import copy
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchline import bundle, cli, diagnostics, grading, router, session, worker

MODEL = "example/local-v1:free"
ROUTE = "a"*64
BAD = {"action":"example","sql":"SELECT * FROM"}
FIX = grading.controls("queue")["reference"]


class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(TemporaryDirectory()))
        self.index=0
        self.blocked=self.enterContext(patch.object(router,"_wire",side_effect=AssertionError))
        self.key=self.enterContext(patch.object(router,"_key",side_effect=AssertionError))

    def tearDown(self):
        self.blocked.assert_not_called()
        self.key.assert_not_called()

    def attempt(self, first=BAD, second=FIX, arm="A"):
        self.index+=1
        self.path=self.root/str(self.index)
        replies=iter((first,second))
        def complete(model,provider,messages,timeout,*,expected_digest):
            self.assertEqual(expected_digest,ROUTE)
            router._dispatch.get()()
            answer=next(replies)
            return dict(text=answer if type(answer) is str else json.dumps(answer),model=model,
                        provider="Unit",route_digest=ROUTE,
                        usage=dict(total_tokens=7,prompt_tokens=4,completion_tokens=3,cost=0))
        with patch.object(router,"complete",side_effect=complete) as mock:
            r=session.record(self.path,"queue",arm,"live",model=MODEL,provider="unit",
                             route=ROUTE,trial="mock",cohort="pilot")
        self.assertEqual(r["requests"],mock.call_count)
        self.assertEqual(session.inspect_record(self.path),r)
        return r

    def unavailable(self,record,reason,category="unavailable"):
        state=session.diagnostic_state(record)
        self.assertEqual((state["reason"],state["classification"]),(reason,category))
        self.assertFalse(state["eligible"])
        self.assertFalse(state["available"])
        self.assertEqual(record["requests"],1)
        self.assertEqual(len(record["usage"]),1)
        self.assertEqual(session.summary(record)["tokens"],7)
        self.assertEqual(record["observed_model"],MODEL)
        self.assertEqual(record["observed_provider"],"Unit")
        self.assertEqual(record["trial"],"mock")
        self.assertIsNone(record["submission"])
        self.assertIsNone(session.performance_value(record))
        with patch.object(worker,"execute",side_effect=AssertionError) as rerun:
            replay=session.replay(self.path)
        rerun.assert_not_called()
        self.assertTrue(replay["unavailable"])
        self.assertFalse(replay["matches"])
        self.assertFalse(replay["new_inference"])
        report=session.compare([self.path])
        self.assertIsNone(report["blocks"][0]["observed"]["A"])
        self.assertNotIn("contrasts",report["blocks"][0])

    def test_worker_outages_never_send_a_second_request(self):
        for code in sorted(worker.INFRA_ERRORS):
            with self.subTest(code=code),patch.object(worker,"execute",return_value=[worker._error(code)]):
                self.unavailable(self.attempt(second="not JSON"),code)

    def test_missing_short_or_contradictory_worker_evidence(self):
        for batch in (None, [], [{}], [worker._error("timeout")]*2):
            with self.subTest(batch=batch),patch.object(worker,"execute",return_value=batch):
                self.unavailable(self.attempt(),"incomplete_worker_response","incomplete")
        with patch.object(worker,"execute",return_value=[dict(worker._error("timeout"),ok=True)]):
            self.unavailable(self.attempt(),"invalid_worker_response","unverified")

    def test_local_evaluator_failure_cannot_become_a_model_error(self):
        with patch.object(grading,"_oracle",side_effect=ValueError("never echo local exception")):
            r=self.attempt()
        self.unavailable(r,"local_evaluation_failure")
        self.assertNotIn("never echo",json.dumps(r))

    def test_interrupted_diagnostics(self):
        for cause in (KeyboardInterrupt,InterruptedError,EOFError):
            with self.subTest(cause=cause),patch.object(worker,"execute",side_effect=cause):
                r=self.attempt()
                self.assertEqual(r["status"],"interrupted")
                self.unavailable(r,"diagnostic_interrupted","interrupted")

    def test_invalid_arguments_are_observed_model_failures(self):
        for proposal in ({"action":"example"},dict(BAD,extra=True),dict(BAD,sql=False),
                         dict(BAD,sql=" "),dict(BAD,sql="z"*4097),dict(BAD,action="review")):
            with self.subTest(fields=list(proposal)),patch.object(worker,"execute") as execute:
                r=self.attempt(first=proposal)
                execute.assert_not_called()
                self.assertEqual(session.diagnostic_state(r)["classification"],"invalid_tool_arguments")
                self.assertEqual((r["status"],r["requests"],session.performance_value(r)),("failed",1,0))
        r=self.attempt(first=BAD,second=BAD)
        self.assertEqual(session.summary(r)["diagnostic_requests"],2)
        self.assertEqual((r["failure"],session.performance_value(r)),("repair budget exhausted",0))

    def test_broken_rpc_and_invalid_feedback_are_not_sent_back(self):
        for value in (None,{},{"error":{"code":-32602}},
                      {"id":1,"jsonrpc":"2.0","result":{"isError":False,
                       "content":[{"type":"text","text":"untrusted reply"}]}}):
            with self.subTest(value=value),patch.object(session,"rpc",return_value=value):
                r=self.attempt()
                self.unavailable(r,"invalid_diagnostic_transport","unverified")
                self.assertNotIn("untrusted reply",json.dumps(r))

    def test_candidate_syntax_output_and_work_errors_allow_correction(self):
        for sql,reason in [(BAD["sql"],"invalid_query"),
                           ("SELECT 1 FROM holds a, holds b, holds c, holds d","output_limit"),
                           ("SELECT count(*) FROM "+", ".join("holds t"+str(n) for n in range(12)),"work_limit")]:
            with self.subTest(reason=reason):
                r=self.attempt(first={"action":"review","sql":sql},arm="D")
                diagnostic=session.diagnostic_state(r)
                self.assertEqual((diagnostic["classification"],diagnostic["reason"]),("candidate_error",reason))
                self.assertEqual((r["requests"],session.performance_value(r)),(2,1))
                self.assertTrue(session.replay(self.path)["matches"])
        r=self.attempt(second="{")
        self.assertEqual((r["requests"],session.performance_value(r)),(2,0))

    def test_replay_detects_missing_altered_diagnostic_even_after_resealing(self):
        r=self.attempt()
        def reseal(receipt,n):
            receipt.pop("digest")
            receipt["digest"]=bundle.digest(receipt)
            path=self.root/f"changed-{n}.json"
            session.write(path,receipt)
            return path
        for mode in ("missing","forged","bad fields","query"):
            changed=copy.deepcopy(r)
            event=next(e for e in changed["events"] if e["action"]=="diagnostic")
            if mode=="missing":
                changed["events"].remove(event)
            elif mode=="query":
                event["query"]="SELECT 42"
            elif mode=="bad fields":
                event["diagnostic"]["available"]=False
            else:
                text=event["feedback"]["result"]["content"][0]
                fields=json.loads(text["text"])
                fields["public_example"]["passed"]=True
                text["text"]=bundle.encoded(fields).decode()
                event["feedback_digest"]=bundle.digest(event["feedback"])
            path=reseal(changed,mode)
            self.assertFalse(session.diagnostic_state(changed)["consistent"])
            self.assertIsNone(session.performance_value(changed))
            self.assertTrue(session.replay(path)["unavailable"])
            self.assertIsNone(session.compare([path])["blocks"][0]["observed"]["A"])
        with patch.object(worker,"execute",return_value=[worker._error("timeout")]):
            self.assertTrue(session.replay(self.path)["unavailable"])

    def test_recovered_exclusion_preserves_diagnostic_and_usage(self):
        with patch.object(worker,"execute",return_value=[worker._error("timeout")]):
            self.attempt()
        unfinished=self.root/"partial"
        unfinished.mkdir()
        for path in self.path.glob("*.json"):
            if path.name!="result.json":
                (unfinished/path.name).write_bytes(path.read_bytes())
        recovered=session.recover(unfinished)
        self.assertEqual(recovered["status"],"interrupted")
        self.assertEqual(session.diagnostic_state(recovered)["reason"],"timeout")
        self.assertEqual(session.summary(recovered)["tokens"],7)
        self.assertIsNone(session.performance_value(recovered))

    def test_incomplete_reply_route_and_old_protocol_leave_no_contrast(self):
        r=self.attempt(second="{")
        self.assertEqual(session.performance_value(r),0)
        for action in ("dispatch","reserved","response"):
            altered=copy.deepcopy(r)
            altered["events"].remove(next(e for e in altered["events"] if e["action"]==action))
            self.assertIsNone(session.performance_value(altered))
        self.assertIsNone(session.performance_value(dict(r,observed_model=None)))
        self.assertIsNone(session.performance_value(dict(r,harness="0.2.0")))
        prior=dict(r,harness="0.2.0")
        prior.pop("digest")
        prior["digest"]=bundle.digest(prior)
        path=self.root/"prior.json"
        session.write(path,prior)
        self.assertEqual(session.compare([path])["blocks"],[])

    def test_final_verifier_unavailable_or_incomplete_on_replay(self):
        self.attempt()
        for observed in (None,{},{"unavailable":True}):
            with patch.object(session,"grade",return_value=observed):
                replay=session.replay(self.path)
                self.assertTrue(replay["unavailable"])
                self.assertFalse(replay["matches"])

    def test_operator_deadline_during_local_verification_is_not_a_model_failure(self):
        for verdict in ("evaluation incomplete","evaluation unavailable",None):
            clock=[10.0]
            def finish_late(task,submission,seed):
                clock[0]+=181
                if verdict is not None:
                    return {"unavailable":True,"observation":verdict}
                return grading.grade(task,submission,seed)
            with patch.object(session,"time") as wall, patch.object(session,"grade",side_effect=finish_late):
                wall.monotonic.side_effect=lambda:clock[0]
                result=self.attempt(first=FIX)
            self.assertEqual(result["status"],"unavailable")
            self.assertEqual(session.summary(result)["observation"],verdict or "evaluation unavailable")
            self.assertIsNone(session.performance_value(result))
            self.assertIsNone(session.summary(result)["regression"])
            self.assertTrue(session.replay(self.path)["unavailable"])

    def test_desk_exposes_unavailability_as_exit_three(self):
        project=self.root/"desk"
        bundle.initialise(project,"queue","D")
        with patch.object(worker,"execute",return_value=[worker._error("timeout")]), \
                redirect_stdout(io.StringIO()) as out:
            code=cli.main(["desk",str(project),"--review"])
        self.assertEqual(code,3)
        result=json.loads(out.getvalue())
        self.assertFalse(result["diagnostic"]["available"])
        self.assertIsNone(result["public_example"]["passed"])
