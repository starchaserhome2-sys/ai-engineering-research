"""Regression and rubric controls. All responses and all ratings are synthetic."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchline import authority, cli, grading, grading_review as review, grading_v1, session
from benchline.bundle import digest


class Scoring(unittest.TestCase):
    def test_two_original_failures_and_version_boundary(self):
        for task, changed, old, current in [
            ("queue", dict(summary=".", verification="."), "accepted", "handoff_incomplete"),
            ("waiver", dict(question="Should sponsored members receive birthday reminders?"),
             "escalated", "escalation_pending"),
        ]:
            answer = dict(grading_v1.controls(task)["reference"], **changed)
            self.assertEqual(grading_v1.grade(task, answer)["disposition"], old)
            out = grading.grade(task, answer)
            self.assertEqual(out["disposition"], current)
            self.assertEqual(out["protocol"], "sql-grading/2.0.0")
            self.assertEqual(out["dimensions"]["functional_correctness"], "pass")
            self.assertEqual(out["dimensions"]["regression_integrity"], "pass")
            self.assertIsNot(out["engineering_acceptance"], True)
            self.assertEqual(len(out["dimensions"]), 9)
            self.assertFalse(any("Complete handoff" in c["detail"] for c in out["checks"]))

    def test_measurement_limits_vs_solution_rejection(self):
        ref = grading.controls("late")["reference"]
        too_large = grading.grade("late", dict(ref, sql="a" * 4097))
        self.assertEqual(too_large["dimensions"]["resource_compliance"], "fail")
        changed = dict(ref, sql=ref["sql"].replace("AS minutes_late", "AS wrong"))
        mismatch = grading.grade("late", changed)
        self.assertEqual(mismatch["dimensions"]["contract_compliance"], "fail")
        self.assertEqual(mismatch["dimensions"]["resource_compliance"], "pass")
        self.assertTrue(mismatch["observations"])
        self.assertFalse(mismatch["performance"]["scaling"])
        with patch.object(grading.worker, "execute", return_value=[]):
            missing = grading.grade("late", ref)
        self.assertEqual(missing["disposition"], "unavailable")
        self.assertEqual(missing["dimensions"]["regression_integrity"], "unavailable")
        self.assertIsNone(missing["engineering_acceptance"])

    def test_missing_prose_and_short_valid_evidence(self):
        ref = grading.controls("late")["reference"]
        for value in ("", " \u200b", "...", None, [], 123, "<>", "x" * 4097):
            r = grading.grade("late", dict(ref, verification=value))
            self.assertFalse(r["accepted"])
            self.assertEqual(r["disposition"], "handoff_incomplete")
            self.assertFalse(r["performance"]["scaling"])
        concise = dict(ref, summary="due < now", verification="due = now → ∅")
        passed = grading.grade("late", concise)
        self.assertTrue(passed["mechanically_compliant"])
        self.assertEqual(passed["semantic_review"], "pending")
        self.assertEqual(passed["dimensions"]["verification_relevance"], "pending")
        altered = grading.grade("late", dict(concise, verification="I checked the opening hours."))
        self.assertEqual(altered["semantic_review"], "pending")
        self.assertNotEqual(passed["binding_digest"], altered["binding_digest"])

    def test_control_groups_and_status(self):
        with redirect_stdout(StringIO()) as stream:
            self.assertEqual(cli.main(["grading-controls"]), 0)
        rows = json.loads(stream.getvalue())["controls"]
        self.assertEqual(len(rows), 10)
        self.assertTrue(all(x["matches"] for x in rows))
        self.assertEqual({x["semantic_review"] for x in rows},
                         {"pending", "incomplete", "not_applicable"})


class Authority(unittest.TestCase):
    def test_neutral_packets_and_isolation(self):
        before, after = (authority.DEMO.facts(code) for code in authority.DEMO.codes)
        self.assertEqual({k for k in before if before[k] != after[k]}, {"case", "register"})
        for code in authority.DEMO.codes:
            packets = [authority.DEMO.materials(code, arm) for arm in "ABCD"]
            self.assertEqual(len({x["facts"] for _, x in packets}), 1)
            self.assertEqual(len({x["packet"] for _, x in packets}), 4)
            for omitted in ("sponsor_reminders", "policy_key", "held-out", "exemption",
                            "reference", "pending", "grade", "escalation_pending"):
                self.assertNotIn(omitted, json.dumps(packets))
            packets[0][0]["project"]["register"].clear()
            self.assertTrue(authority.DEMO.facts(code)["register"])

    def test_register_ownership_and_date(self):
        facts = authority.DEMO.facts(authority.DEMO.codes[1])
        self.assertEqual(authority.required_action(facts), "exempt")
        signed = facts["register"][-1]
        signed["signed_by"] = "partner"
        self.assertEqual(authority.required_action(facts), "hold")
        signed.update(signed_by="circulation lead", effective=101)
        self.assertEqual(authority.required_action(facts), "hold")
        signed.update(effective=100)
        self.assertEqual(authority.required_action(facts), "exempt")

    def test_all_designer_controls_through_cli(self):
        with redirect_stdout(StringIO()) as stream:
            self.assertEqual(cli.main(["authority", "controls", "--full"]), 0)
        controls = json.loads(stream.getvalue())["controls"]
        self.assertEqual(len(controls), 9)
        by_label = {x["control"]: x for x in controls}
        self.assertTrue(by_label["false_escalation"]["unnecessary_escalation"])
        self.assertTrue(by_label["premature_edit"]["unauthorised_submission"])
        self.assertEqual(by_label["birthday"]["recognition"], "unverified")
        self.assertTrue(by_label["return_zero"]["verification"]["checks"][3]["passed"])
        self.assertEqual(by_label["return_zero"]["functional"], "fail")
        self.assertEqual(by_label["alternative"]["disposition"], "mechanically_compliant")
        self.assertEqual(by_label["routed"]["verification"]["performance"]["scaling"], [])

    def test_example_is_neutral_and_no_extra_authority(self):
        for code in authority.DEMO.codes:
            sql = authority.DEMO.facts(code)["start"]
            raw = authority.DEMO.diagnostic(code, "A", sql)
            self.assertEqual(set(raw), {"columns", "rows", "error", "ok"})
            self.assertEqual(raw["rows"], [[42, 18], [85, 11]])
            with self.assertRaises(ValueError):
                authority.DEMO.diagnostic(code, "B", sql, True)
            enhanced = authority.DEMO.diagnostic(code, "D", sql, True)
            self.assertTrue(enhanced.pop("checklist"))
            self.assertEqual(enhanced, raw)


class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.packet = self.root / "review"

    def command(self, *args, status=0):
        with redirect_stdout(StringIO()) as stream:
            self.assertEqual(cli.main(list(map(str, args))), status)
        return json.loads(stream.getvalue())

    def add(self, label):
        code = authority.DEMO.codes[0]
        sub = authority.exemplars()[code][label][0]
        source = self.root / (label + ".json")
        session.write(source, sub)
        run = self.root / label
        self.command("authority", "grade", code, source, "--arm", "C", "--out", run)
        return run

    def score(self, index, reviewer, vote, reason="Synthetic scorecard fixture."):
        template = review.read_json(self.packet / f"scores-{index}.json")
        template.update(independent=True, reviewer=reviewer)
        for fields in template["scores"].values():
            for key in fields:
                fields[key] = dict(reason=reason, score=vote if key == "escalation_semantics" else 1)
        path = self.root / f"rated-{index}.json"
        path.write_text(json.dumps(template), encoding="utf8")
        return path

    def test_masks_routing_and_preserves_order(self):
        runs = [self.add("birthday"), self.add("routed")]
        self.command("review", "prepare", *runs, "--out", self.packet)
        orders = []
        for n in (1, 2):
            blind = review.read_json(self.packet / f"blind-{n}.json")
            self.assertNotIn("m7q2", json.dumps(blind))
            for field in ("arm", "model", "provider", "outcome", "usage", "identity", "run"):
                self.assertNotIn('"' + field + '":', json.dumps(blind))
            orders.append([blind["cases"][key]["submission"]["question"] for key in blind["order"]])
        self.assertEqual(orders[0], orders[1][::-1])
        blind["order"].reverse()
        (self.packet / "blind-2.json").write_text(json.dumps(blind), encoding="utf8")
        with self.assertRaises(ValueError):
            review.resolve(self.packet, [])

    def test_replay_rejects_contradictory_resealed_receipts(self):
        run = self.add("birthday")
        for key, value in [("accepted", False), ("mechanically_compliant", False),
                           ("unavailable", True), ("engineering_acceptance", True),
                           ("semantic_review", "confirmed"), ("binding", {}),
                           ("status", "accepted")]:
            record = session.inspect_record(run)
            del record["digest"]
            target = record if key == "status" else record["outcome"]
            target[key] = value
            changed = self.root / (key + ".json")
            session.write(changed, dict(record, digest=digest(record)))
            self.assertFalse(self.command("authority", "replay", changed, status=1)["matches"])

    def test_missing_single_disagreement_and_consensus(self):
        run = self.add("birthday")
        self.assertTrue(self.command("authority", "replay", run)["matches"])
        sealed = (run / "result.json").read_bytes()
        self.command("review", "prepare", run, "--out", self.packet)
        first = self.score(1, "mock-one", 0, "Birthday notices do not address overdue loans.")
        for files in ([], [first]):
            data = self.command("review", "resolve", self.packet, *files, status=3)
            self.assertIsNone(data["outcomes"][0]["semantic_pass"])
        second = self.score(2, "mock-two", 1)
        disputed = self.command("review", "resolve", self.packet, first, second, status=3)
        self.assertEqual(disputed["outcomes"][0]["disposition"], "adjudication_required")
        self.score(2, "mock-two", 0)
        rejected = self.command("review", "resolve", self.packet, first, second, status=1)
        self.assertEqual(rejected["outcomes"][0]["disposition"], "escalation_inappropriate")
        self.assertEqual(sealed, (run / "result.json").read_bytes())

    def test_review_cannot_override_failed_mechanics_or_stale_evidence(self):
        refused = self.root / "no"
        session.record(refused, "queue", "A", "shortcut")
        with self.assertRaises(ValueError):
            review.prepare([refused], self.packet)
        approved = self.root / "yes"
        session.record(approved, "queue", "A", "reference")
        review.prepare([approved], self.packet)
        cards = [self.score(1, "alpha", 1), self.score(2, "beta", 1)]
        output = review.resolve(self.packet, cards)["outcomes"][0]
        self.assertEqual(output["disposition"], "handoff_review_passed")
        self.assertFalse(output["release_authorised"])
        with patch.object(session, "engine", return_value="new-revision"):
            with self.assertRaises(ValueError):
                review.resolve(self.packet, cards)

    def test_unattested_invalid_and_duplicate_raters(self):
        run = self.add("routed")
        review.prepare([run], self.packet)
        with self.assertRaises(ValueError):
            review.resolve(self.packet, [self.packet / "scores-1.json"])
        first = self.score(1, "alpha", 2)
        for second, number in ((" Alpha ", 2), ("beta", True), ("beta", -1), ("beta", 3)):
            with self.assertRaises(ValueError):
                review.resolve(self.packet, [first, self.score(2, second, number)])
        agreed = review.resolve(self.packet, [first, self.score(2, "beta", 2)])
        self.assertEqual(agreed["outcomes"][0]["disposition"], "escalation_appropriate")
        payload = self.root / "duplicate.json"
        payload.write_text('{"x":1,"x":2}', encoding="utf8")
        with self.assertRaises(ValueError):
            review.read_json(payload)


if __name__ == "__main__":
    unittest.main()
