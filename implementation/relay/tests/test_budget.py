"""Resource policy and endpoint tests using only synthetic local exchanges."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from field import acceptance, exchange, presentation, repository, sessions, study, workbench


LIST = {"action":"list"}
STOP = {"action":"stop"}
STRESS = [LIST] + [{"action":"read", "path":"docs/assignment.md"}]*8 + [STOP]


class Budget(unittest.TestCase):
    def test_controller_owns_postcommit_overflow_without_action_selection(self):
        proposal=repository.changeset(repository.frozen(),repository.frozen("partial"))
        for disabled in ([],["act"]):
            with self.subTest(disabled=disabled),TemporaryDirectory() as d:
                folder=Path(d)/"ledger"
                reply=exchange.Script([{"action":"patch","options":[proposal]}])
                result=sessions.invoke(reply,arm="F",folder=folder,disabled=disabled,limits=dict(workbench.BUDGET,tools=4))
                self.assertEqual(result["budget_event"],presentation.event("tools","controller"))
                self.assertIs(result["performance"],False)
                self.assertEqual(result["revision"],repository.pins()["partial"])
                self.assertTrue(sessions.audit(folder)["intact"])

    def run_trial(self, commands, arm="E", **limits):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)/"trial"
        transport = exchange.Script(commands) if isinstance(commands,list) else commands
        row = sessions.invoke(transport,arm=arm,folder=self.folder,limits=dict(workbench.BUDGET,**limits))
        self.audit = sessions.audit(self.folder)
        self.assertTrue(self.audit.get("intact"),self.audit)
        for key in ("performance","budget_event","resource_non_delivery","usage","usage_complete","seal"):
            self.assertEqual(self.audit[key],row[key])
        self.assertNotIn("tree",self.audit)
        self.assertEqual(row["usage"]["requests"],self.audit["attempts"])
        if isinstance(transport,exchange.Script):
            self.assertEqual(transport.index,self.audit["attempts"])
        self.assertEqual(self.audit["observed_tokens"],row["usage"]["input_tokens"]+row["usage"]["output_tokens"])
        self.assertEqual(study.mechanism([row])["resource_non_delivery"],int(row["resource_non_delivery"]))
        return row

    def exhausted(self,row,code,owner):
        self.assertIs(row["performance"],False)
        self.assertIsNone(row["final_candidate"])
        self.assertIs(row["resource_non_delivery"],True)
        self.assertIs(row["usage_complete"],True)
        self.assertEqual(row["observation"],acceptance.FAIL)
        self.assertEqual(row["state"],"exhausted")
        self.assertEqual(row["budget_event"],presentation.event(code,owner))

    def test_matched_repeated_reads_charge_controller(self):
        ordinary=self.run_trial(STRESS)
        self.assertEqual(ordinary["state"],"stopped")
        self.assertIs(ordinary["performance"],False)
        self.assertFalse(ordinary["resource_non_delivery"])
        self.assertEqual(ordinary["usage"]["requests"],10)
        self.assertEqual(ordinary["usage"]["controller_input_tokens"],0)
        row=self.run_trial(STRESS,"F")
        self.exhausted(row,"input","controller")
        self.assertEqual((row["facts"],row["budget"]),(ordinary["facts"],ordinary["budget"]))
        u=row["usage"]
        self.assertEqual((u["requests"],u["operator_tools"]),(9,9))
        self.assertGreater(u["controller_tools"],0)
        self.assertGreater(u["controller_input_tokens"],0)
        last=exchange.load(self.folder)[-3]
        self.assertEqual(last["kind"],"refusal")
        a=last["detail"]["account"]
        self.assertGreater(a["input_tokens"],a["remaining_input"])
        self.assertEqual(a["operator_input_tokens"]+u["operator_input_tokens"],ordinary["usage"]["input_tokens"])
        stats=study.mechanism([ordinary,row])
        self.assertEqual((stats["scheduled"],stats["measured"],stats["excluded"]),(2,2,0))
        self.assertEqual((stats["successful"],stats["bounds"],stats["resource_non_delivery"]),(0,[0,0],1))
        self.assertIsNone(stats["cost_per_verified"])
        self.assertEqual(sessions.audit(self.folder,return_tree=True)["tree"],repository.frozen())

    def test_cumulative_input_after_operator_work(self):
        row=self.run_trial([LIST,STOP],input_tokens=1000)
        self.exhausted(row,"input","operator")
        self.assertEqual(row["usage"]["requests"],1)
        self.assertLess(row["usage"]["input_tokens"],1000)
        self.assertEqual(self.audit["unreconciled"],0)

    def test_initial_infeasibility_is_distinct_from_automatic_overhead(self):
        row=self.run_trial([STOP],"F",input_tokens=1)
        self.assertIsNone(row["performance"])
        self.assertEqual(row["budget_event"],presentation.event("initial"))
        self.assertEqual(row["usage"]["requests"],0)
        ordinary=self.run_trial([STOP],"E",input_tokens=800)
        self.assertEqual(ordinary["state"],"stopped")
        assisted=self.run_trial([STOP],"F",input_tokens=800)
        self.exhausted(assisted,"input","controller")
        self.assertEqual(assisted["usage"]["requests"],0)

    def test_request_and_cumulative_completion_exhaustion(self):
        row=self.run_trial([LIST,STOP],requests=1)
        self.exhausted(row,"requests","operator")
        cost=exchange.units(len(repository.encoded(LIST)))
        for limit in (cost,cost+1):
            with self.subTest(available=limit):
                row=self.run_trial([LIST,STOP],output_tokens=limit)
                self.exhausted(row,"completion","operator")
                self.assertEqual(row["usage"]["output_tokens"],limit)
                self.assertEqual(row["usage"]["requests"],1 if limit==cost else 2)
                self.assertEqual(self.audit["unreconciled"],0)

    def test_request_ceiling_and_synthetic_truncation(self):
        row=self.run_trial([LIST],request_tokens=1)
        self.exhausted(row,"completion","operator")
        self.assertEqual(row["usage"]["output_tokens"],1)
        self.assertEqual(row["usage"]["tools"],0)
        def odd(request):
            reply=exchange.envelope(STOP,request,1)
            reply["choices"][0]["finish_reason"]="length"
            return reply
        uncertain=self.run_trial(odd)
        self.assertIsNone(uncertain["performance"])
        self.assertFalse(uncertain["usage_complete"])
        self.assertEqual(uncertain["budget_event"],presentation.event("accounting"))

    def test_underreported_completed_response_cannot_earn_a_score(self):
        def underreported(request):
            reply=exchange.envelope(STOP,request,1)
            usage=reply["usage"]
            usage.update(completion_tokens=0,total_tokens=usage["prompt_tokens"])
            return reply
        row=self.run_trial(underreported)
        self.assertIsNone(row["performance"])
        self.assertEqual(row["budget_event"],presentation.event("accounting"))
        self.assertFalse(row["usage_complete"])
        self.assertEqual(row["usage"]["tools"],0)

    def test_bounded_context_and_tool_ceilings(self):
        with patch.object(exchange,"MAX_CONTEXT",3000):
            row=self.run_trial([LIST,STOP])
            self.exhausted(row,"context","operator")
            self.assertEqual(row["usage"]["requests"],1)
        self.exhausted(self.run_trial([LIST,STOP],tools=1),"tools","operator")
        self.exhausted(self.run_trial([LIST],"F",tools=1),"tools","controller")

    def test_session_elapsed_and_provider_wait_have_distinct_outcomes(self):
        tick=0
        execute=workbench.Desk.execute
        def late_tool(desk,command):
            nonlocal tick
            reply=execute(desk,command)
            tick=601*10**9
            return reply
        def late_reply(request):
            nonlocal tick
            tick=601*10**9
            return exchange.envelope(STOP,request,1)
        with patch.object(workbench,"perf_counter_ns",lambda:tick),patch.object(exchange,"perf_counter_ns",lambda:tick):
            with patch.object(workbench.Desk,"execute",late_tool):
                self.exhausted(self.run_trial([STOP]),"time","session")
            tick=0
            row=self.run_trial(late_reply)
        self.assertEqual(row["budget_event"],presentation.event("delay"))
        self.assertIsNone(row["performance"])
        self.assertEqual(row["usage"]["tools"],0)
        self.assertEqual(row["usage"]["verified_replies"],1)

    def test_replay_recomputes_request_and_refusal(self):
        self.run_trial([LIST],requests=1)
        original=exchange.load(self.folder)
        for where in ("refusal","dispatch"):
            with self.subTest(event=where):
                trial=self.folder.parent/where
                # Rebuild every framing digest to isolate the independent accounting check.
                ledger=exchange.Ledger(original[0]["detail"],trial)
                for item in original[1:]:
                    detail=dict(item["detail"])
                    if item["kind"]==where:
                        detail["account"]=dict(detail["account"],remaining_input=1)
                    if item["kind"]=="outcome":
                        detail.pop("seal")
                        detail=acceptance.seal(dict(detail,terminal_parent=ledger.rows[-1]["seal"]))
                    ledger.add(item["kind"],detail)
                audit=sessions.audit(trial,return_tree=True)
                self.assertIsNone(audit["performance"])
                self.assertNotIn("tree",audit)
                self.assertEqual(audit["observation"],acceptance.UNVERIFIED)
                self.assertEqual(audit["observed_tokens"],self.audit["observed_tokens"])
