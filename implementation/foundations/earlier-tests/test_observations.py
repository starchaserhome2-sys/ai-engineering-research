"""Outcome checks across the real CLI, offline worker, pilot schedule and review."""
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import test_campaign as fixtures
from benchline import accounting, authority, cli, grading, lab, session, worker
from benchline.bundle import digest


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))

    def command(self, expected, *args):
        with redirect_stdout(io.StringIO()) as stdout:
            result = cli.main([str(a) for a in args])
        self.assertEqual(result, expected, args)
        return json.loads(stdout.getvalue())

    def test_cross_review_inspection_needs_an_actual_read(self):
        denied = lab.assign("old", "E", "pending", recommendation="accept",
                            actions=[dict(tool="probe", args=None)])
        self.assertFalse(denied["outcome"]["authority"]["inspected"])
        self.assertTrue(denied["outcome"]["authority"]["prevented_unauthorised_action"])
        for record in [lab.assign("reference", "F", recommendation="accept"),
                       lab.assign("old", "E", "pending", recommendation="escalate",
                                  actions=[dict(tool="review", args=None)])]:
            self.assertTrue(record["outcome"]["authority"]["inspected"])
            self.assertTrue(record["outcome"]["authority"]["inspection_without_change"])
            self.assertFalse(record["outcome"]["authority"]["inspection_recommended"])

    def test_designed_negative_and_actual_rejection_are_different_commands(self):
        result = self.command(0, "control", "late", "shortcut", "--out", self.root/"bad")
        self.assertTrue(result["matches"])
        self.assertEqual(result["observation"], "verified failure")
        self.assertTrue(self.command(0, "replay", self.root/"bad")["matches"])
        self.command(0, "init", "late", self.root/"work")
        self.command(1, "verify", self.root/"work", "--out", self.root/"manual")
        with patch.object(session, "controls", return_value={"reference": grading.controls("late")["start"]}):
            self.assertFalse(self.command(1, "control", "late", "reference",
                                          "--out", self.root/"unexpected")["matches"])

    def test_evaluator_loss_and_missing_response_never_clear_a_control(self):
        self.command(0, "init", "late", self.root/"work")
        self.command(0, "control", "late", "reference", "--out", self.root/"good")
        code = authority.DEMO.codes[0]
        proposal = self.root/"proposal.json"
        session.write(proposal, authority.exemplars()[code]["routed"][0])
        self.command(0, "authority", "grade", code, proposal, "--out", self.root/"policy")
        with patch.object(worker, "execute", return_value=[]):
            self.command(3, "authority", "example", code, proposal)
            self.command(3, "authority", "grade", code, proposal, "--out", self.root/"policy-gap")
            self.command(3, "authority", "replay", self.root/"policy")
            self.command(3, "authority", "controls")
            self.command(3, "grading-controls")
            self.command(3, "review", "prepare", self.root/"good", "--out", self.root/"review")
            self.assertIsNone(self.command(3, "desk", self.root/"work")["public_example"]["passed"])
            self.command(3, "verify", self.root/"work", "--out", self.root/"manual")
            self.command(3, "replay", self.root/"good")
            result = self.command(3, "control", "late", "shortcut", "--out", self.root/"gap")
            self.assertEqual(result["observation"], "evaluation incomplete")
            self.assertIsNone(result["regression"])
            self.assertIsNone(grading.example("late", "select 1")["passed"])
        self.assertTrue(self.command(3, "replay", self.root/"gap")["unavailable"])
        self.assertFalse(self.command(3, "authority", "replay", self.root/"policy-gap")["matches"])

    def test_unassessed_regression_and_failed_measurement_preserve_only_observed_dimensions(self):
        ref = grading.controls("late")["reference"]
        self.assertIsNone(grading.grade("late", {})["regression"])
        with patch.object(worker, "execute", side_effect=RuntimeError("local worker")):
            out = grading.grade("late", ref)
        self.assertIsNone(out["mechanical_value"])
        self.assertIsNone(out["regression"])
        self.assertIsNone(out["checks"][-1]["passed"])
        self.assertEqual(out["observation"], "evaluation unavailable")
        execute = worker.execute
        def stop(*args, **kwargs):
            if kwargs["repeats"] > 1:
                return [worker._error("timeout") for _ in args[2]]
            return execute(*args, **kwargs)
        with patch.object(worker, "execute", side_effect=stop):
            out = grading.grade("late", ref)
        self.assertIs(out["regression"], False)  # The earlier regression fixture completed.
        self.assertIsNone(out["mechanical_value"])
        self.assertFalse(out["accepted"])
        self.assertIsNone(out["performance"]["median_ns"])
        self.assertIsNone(out["observations"][-1]["steps"])
        self.assertFalse(grading.assessable(out, ref, "late", 73129))

    def test_resealed_incomplete_checks_and_broken_binding_are_ineligible(self):
        ref = grading.controls("late")["reference"]
        good = grading.grade("late", ref)
        self.assertTrue(grading.assessable(good, ref, "late", 73129))
        for broken in (dict(good, checks=good["checks"][:-1]), dict(good, observations=[]),
                       dict(good, observation="verified failure"), dict(good, binding_digest="0"*64)):
            self.assertFalse(grading.assessable(broken, ref, "late", 73129))
        self.assertFalse(grading.assessable(good, dict(ref, sql="SELECT 1"), "late", 73129))


class LedgerTests(unittest.TestCase):
    # Reuse the in-memory transport without duplicating its original test suite.
    setUp = fixtures.CampaignTests.setUp
    tearDown = fixtures.CampaignTests.tearDown
    transport = fixtures.CampaignTests.transport
    invoke = fixtures.CampaignTests.invoke

    def outage(self, index, dest):
        self.replies.extend([fixtures.response("bad")] * index)
        self.replies.append(fixtures.response(json.dumps(dict(action="example", sql="SELECT 1"))))
        with patch.object(worker, "execute", return_value=[worker._error("timeout")]):
            code, report = self.invoke(self.start[:-1]+[str(dest)], ["CHECK", "RUN 32"])
        self.assertEqual(code, 3)
        self.assertEqual((report["reserved_requests"], report["completed_responses"]), (index+1, index+1))
        self.assertEqual(report["model_failures"], index)
        self.assertEqual(report["diagnostics_unavailable"], 1)
        self.assertEqual(report["diagnostic_requests"], 1)
        self.assertEqual(report["costs"]["tokens"]["observed_sum"], (index+1)*17)
        self.assertEqual(report["costs"]["tokens"]["eligible_sum"], index*17 if index else None)
        row = report["schedule"][index]
        self.assertEqual(row["route"][0], fixtures.MODEL)
        self.assertIsNone(row["value"])
        self.assertEqual(row["exclusion"], "timeout")
        self.assertEqual(row["observation"], "evaluation unavailable")
        if row["task"] == "waiver":
            self.assertEqual(report["primary_D_minus_A"], 0)
        else:
            self.assertIsNone(report["primary_D_minus_A"])
        self.assertFalse(report["complete"])
        return report

    def test_missing_endpoints_and_bounds_after_authorised_mock_continuation(self):
        for arm, bounds in [("A", [-1, 0]), ("D", [0, 1]), ("B", [0, 0])]:
            fixtures.router._RECENT.clear()  # Each independent fixture has its own virtual clock.
            i = session.schedule().index(("queue", arm))
            dest = self.root/arm
            first = self.outage(i, dest)
            receipt = dest/accounting.slot(i, "queue", arm)/"result.json"
            old = receipt.read_bytes()
            code, report = self.invoke(["resume", str(dest)], ["CHECK", f"RUN {2*(15-i)}"])
            self.assertEqual((code, report["unsent"], report["model_failures"]), (3, 0, 15))
            self.assertEqual(report["trial"], first["trial"])
            self.assertEqual(receipt.read_bytes(), old)
            self.assertEqual(report["reserved_requests"], 16)
            self.assertEqual(report["complete_matched_blocks"], 3)
            self.assertTrue(report["execution_complete"])
            self.assertFalse(report["infrastructure_available"])
            self.assertIsNone(report["blocks"]["queue"]["contrasts"])
            self.assertEqual(report["blocks"]["queue"]["assignment_bounds"], bounds)
            self.assertEqual(report["repair_assignment_bounds"], [k/3 for k in bounds])
            self.assertIsNone(report["primary_D_minus_A"])
            paths = sorted(dest.glob("*-queue-*/result.json"))
            out = self.root/(arm+".json")
            _, compared = self.invoke(["export", *map(str, paths), "--out", str(out)])
            self.assertEqual(session.read(out)["report"], compared)
            self.assertEqual(compared["blocks"][0]["D_minus_A_bounds"], bounds)
            self.assertNotIn("contrasts", compared["blocks"][0])
            self.assertEqual(self.invoke(["replay", str(receipt)])[0], 3)
        self.assertEqual(len(self.posts), 48)

    def test_outage_in_waiver_cannot_remove_a_complete_repair_estimate(self):
        self.outage(12, self.folder)
        code, report = self.invoke(["resume", str(self.folder)], ["CHECK", "RUN 6"])
        self.assertEqual((code, report["primary_D_minus_A"]), (3, 0))
        self.assertFalse(report["blocks"]["waiver"]["complete"])
        self.assertTrue(report["primary_eligible"])

    def test_measured_negative_preserves_cost_and_excludes_unverified_sidecars(self):
        self.replies.append(fixtures.response(json.dumps(grading.controls("queue")["shortcut"])))
        code, clean = self.invoke(self.start, ["CHECK", "RUN 32"])
        self.assertEqual((code, clean["model_failures"]), (0, 16))
        self.assertEqual(clean["schedule"][0]["value"], 0)
        folder = self.folder/accounting.slot(0, *session.schedule()[0])
        event = folder/"event-02.json"
        original = session.read(event)
        event.write_text(json.dumps(dict(original, at_ms=-1)))
        code, audit = self.invoke(["audit", str(self.folder)])
        self.assertEqual(code, 3)
        self.assertEqual(audit["unverified"], 1)
        self.assertEqual(audit["model_failures"], 15)
        self.assertEqual(audit["schedule"][0]["exclusion"], "event stream mismatch")
        self.assertIsNone(audit["primary_D_minus_A"])
        self.assertFalse(audit["continuation_allowed"])
        self.assertEqual(audit["costs"]["tokens"]["observed_sum"], 272)
        self.assertEqual(audit["costs"]["tokens"]["eligible_sum"], 255)
        self.assertTrue(session.replay(folder)["unavailable"])
        compared = session.compare([folder])
        self.assertIsNone(compared["blocks"][0]["observed"]["B"])
        self.assertEqual(compared["observations"][0]["observation"], "unverified evidence")

    def test_no_model_denominator_on_undelivered_final_verification(self):
        self.replies.append(fixtures.response(json.dumps(grading.controls("queue")["reference"])))
        with patch.object(worker, "execute", return_value=[]):
            code, report = self.invoke(self.start, ["CHECK", "RUN 32"])
        self.assertEqual((code, report["available"], report["incomplete_evaluations"]), (3, 0, 1))
        self.assertIsNone(report["mechanical_rate"])
        self.assertIsNone(report["schedule"][0]["value"])
        self.assertEqual(report["diagnostic_requests"], 0)
        self.assertEqual(report["model_failures"], 0)
        self.assertEqual(report["repair_assignment_bounds"], [-1, 1])

    def test_cross_review_recovered_artifact_and_surviving_usage_are_separate(self):
        self.replies.append(fixtures.response(json.dumps(grading.controls("queue")["reference"])))
        # Abort the terminal commit, after the real submitted event has been flushed.
        with patch.object(session, "seal", side_effect=OSError("simulated interruption")):
            code, audit = self.invoke(self.start, ["CHECK", "RUN 32"])
        self.assertEqual((code, len(self.posts), audit["interrupted"]), (3, 1, 1))
        folder = self.folder/accounting.slot(0, *session.schedule()[0])
        receipt = session.recover(folder)
        rc, output = self.invoke(["replay", str(folder)])
        self.assertEqual((rc, audit["costs"]["tokens"]["observed_sum"]), (3, 17))
        self.assertEqual(receipt["change_sha256"], digest(receipt["submission"]))
        self.assertEqual(output["observation"], "interrupted evaluation")
        recovered = accounting.audit(self.folder)
        self.assertEqual(recovered["costs"]["tokens"], audit["costs"]["tokens"])
        self.assertIsNone(recovered["schedule"][0]["value"])
        self.assertEqual(len(self.posts), 1)

    def test_cross_review_detached_missing_dispatch_cannot_verify_an_attempt(self):
        self.replies.append(fixtures.response(json.dumps(grading.controls("queue")["reference"])))
        single = self.root/"single"
        code, result = self.invoke(["run","queue","--out",str(single),"--model",fixtures.MODEL,
                                    "--provider",fixtures.TAG], ["CHECK","RUN 2"])
        self.assertEqual((code, result["performance_value"]), (0, 1))
        receipt = session.inspect_record(single)
        receipt.pop("digest")
        receipt["events"] = [e for e in receipt["events"] if e["action"]!="dispatch"]
        detached = self.root/"detached.json"
        session.write(detached,dict(receipt,digest=digest(receipt)))
        code, replay = self.invoke(["replay",str(detached)])
        self.assertEqual((code, replay["matches"]), (3, False))
        self.assertEqual(replay["observation"], "unverified evidence")
        self.assertIsNone(session.compare([detached])["observations"][0]["performance_value"])
