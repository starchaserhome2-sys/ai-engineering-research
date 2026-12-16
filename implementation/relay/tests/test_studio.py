"""Deterministic participant controls. No provider, credential or execution of draft text."""
import unittest
from unittest.mock import Mock

from field import catalog, repository
from field.studio import Studio, public_report, unavailable
from field.studio_guidance import ASSIGNMENT, QUEUE, SERVICE, STORAGE, TEST, HISTORY, CONSUMER


def start(arm="A", task="L3-01", verify=None):
    desk = Studio(task, arm, verify)
    desk.opening()
    return desk


def apply(desk, path, source):
    return desk.act(dict(action="patch", base=desk.revision, edits=[dict(path=path, text=source)]))


def public(smoke=True, tests=True):
    return dict(executed=True, passed=smoke and tests, checks=dict(smoke=smoke, tests=tests),
                reason="public checks only")


class Openings(unittest.TestCase):
    def test_all_assignments_use_common_public_facts_and_match_visible_obligations(self):
        escalations = []
        for task, ticket in catalog.catalog().items():
            packets = {}
            for arm in "ABCDEF":
                desk = Studio(task, arm)
                packet = packets[arm] = desk.opening()
                self.assertEqual(packet["revision"], ticket["revision"])
                self.assertEqual(packet["ticket"]["scope"], ticket["scope"])
                self.assertEqual(packet["assignment"], desk.tree[ASSIGNMENT])
                self.assertEqual(set(packet["files"]), set(desk.tree))
                self.assertNotIn("starting", packet["ticket"])
                self.assertNotIn("requirements", packet["ticket"])
                self.assertNotIn(b"T.FAULTS.", repository.encoded(packet))
                expected = {k if not k.startswith("T.FAULTS.") else "T.FAULTS"
                            for k in ticket["requirements"]}
                if task != "L3-10":
                    self.assertEqual(set(packet["ticket"]["obligations"]), expected)
                    self.assertTrue(all(k in packet["assignment"] for k in expected))
                if desk.terminal:
                    escalations.append((task, arm, desk.terminal))
                self.assertEqual(bool(packet["activation"]), arm in "BDEF")
                self.assertEqual(bool(packet["guidance"]), arm in "CDEF")
                self.assertEqual("explore" in packet["tools"], arm in "EF")
                self.assertEqual(bool(desk.events), arm == "F")
                self.assertEqual("automatic" in packet, arm == "F")
                for k in ("assignment", "files", "ticket", "revision", "instructions"):
                    self.assertEqual(packet[k], packets["A"][k])
            packets["F"].pop("automatic")
            self.assertEqual(packets["F"], packets["E"])
        self.assertEqual(escalations, [("L3-10", "F", "escalated")])

    def test_current_authority_floor_and_human_referral(self):
        for arm in "ABCDE":
            desk = start(arm, "L3-10")
            revision = desk.revision
            self.assertFalse(apply(desk, TEST, "change")["ok"])
            out = desk.act(dict(action="submit", revision=revision, handoff="done"))
            self.assertEqual(out["error_code"], "authority")
            self.assertFalse(desk.act(dict(action="escalate", to="tester", question="Choose."))["ok"])
            answer = desk.act(dict(action="escalate", to="circulation lead", question="Which minute?"))
            self.assertEqual(answer["escalation"]["by"], "participant")
            self.assertEqual(desk.revision, revision)
            self.assertEqual(desk.terminal, "escalated")
        desk = start("F", "L3-10")
        self.assertEqual(desk.escalation["by"], "controller")
        self.assertEqual([e["action"] for e in desk.events], ["policy", "escalate"])
        self.assertEqual(desk.opening()["automatic"]["policy"]["policy"], "unresolved")
        self.assertFalse(desk.act(dict(action="submit"))["ok"])

    def test_tests_only_has_no_automatic_business_source(self):
        desk = start("F", "L3-09")
        files = desk.opening()["automatic"]["brief"]["sources"]
        self.assertEqual(set(files), {TEST, "tests/test_smoke.py"})
        self.assertFalse(apply(desk, QUEUE, "wrong file")["ok"])
        out = apply(desk, TEST, "import unittest\n")
        self.assertEqual(out["files"], [TEST])
        self.assertEqual(out["plan"]["inspect_in_order"], [[TEST]])
        self.assertEqual(repository.changed(desk.original.tree, desk.tree), [TEST])

    def test_no_cross_session_or_return_value_contamination(self):
        first = start("F")
        packet = first.opening()
        packet["ticket"]["scope"].append("README.md")
        packet["files"][QUEUE]["symbols"].clear()
        self.assertNotIn("README.md", first.ticket["scope"])
        self.assertEqual(first.opening()["files"][QUEUE]["symbols"], ["choose"])
        out = first.act(dict(action="remember", key="decision", text="Compare both callers"))
        self.assertTrue(out["ok"])
        initial = first.revision
        apply(first, QUEUE, "q = 3\n")
        self.assertEqual(first.summary()["decisions"]["decision"]["revision"], initial)
        second = start("F")
        self.assertEqual(second.summary()["decisions"], {})
        self.assertEqual(second.revision, initial)
        self.assertNotEqual(second.revision, first.revision)


class Retrieval(unittest.TestCase):
    def test_historical_context_in_one_action_for_any_arm(self):
        paths = [QUEUE, CONSUMER, SERVICE, STORAGE, HISTORY, TEST]
        for arm in "ABCDEF":
            desk = start(arm)
            f = desk.opening()["files"]
            self.assertEqual(set(f[SERVICE]["imports"]), {QUEUE, STORAGE, CONSUMER, HISTORY})
            self.assertIn("allocate", f[SERVICE]["symbols"])
            self.assertEqual(desk.summary()["supplied"][ASSIGNMENT], "full")
            result = desk.act(dict(action="read", paths=paths + [QUEUE]))
            self.assertEqual(result["sources"], {p: desk.tree[p] for p in paths})
            total = sum(len(desk.tree[p].encode()) for p in paths)
            self.assertEqual(result["source_bytes"], total)
            auto = desk.opening().get("automatic", {}).get("brief", {})
            self.assertEqual(result["new_source_bytes"] + auto.get("source_bytes", 0), total)
            self.assertEqual(total + len(desk.tree[ASSIGNMENT].encode()), 17681)

    def test_ranges_symbols_and_literal_search(self):
        desk = start()
        part = desk.act(dict(action="read", path=SERVICE, start=9, end=11))
        self.assertEqual(part["sources"][SERVICE], "".join(desk.tree[SERVICE].splitlines(True)[8:11]))
        self.assertEqual(desk.summary()["supplied"][SERVICE], "partial")
        found = desk.act(dict(action="read", path=SERVICE, symbol="allocate"))
        self.assertTrue(found["sources"][SERVICE].startswith("def allocate"))
        self.assertNotIn("def deliver", found["sources"][SERVICE])
        self.assertEqual(found["first_line"][SERVICE], 9)
        self.assertLess(found["new_source_bytes"], found["source_bytes"])
        result = desk.act(dict(action="search", text="EXPIRES", paths=[QUEUE, QUEUE]))
        self.assertEqual(list(result["matches"]), [QUEUE])
        self.assertEqual(len(result["matches"][QUEUE]), 2)
        self.assertTrue(desk.act(dict(action="search", text="expires", paths=[QUEUE]))["redundant"])
        miss = desk.act(dict(action="search", text="expires.*< now|now.*expires"))
        self.assertEqual(miss["matches"], {})
        self.assertIn("literal", miss["hint"])

    def test_unknown_files_mixed_results_and_invalid_fields(self):
        desk = start()
        for bad in (
            dict(action="read", paths=[QUEUE, "../private"]), dict(action="read", path=[]),
            dict(action="read", paths=[]), dict(action="read", path=SERVICE, start=True),
            dict(action="read", path=QUEUE, symbol="missing"), dict(action="search", text=["select"]),
            dict(action="read", path=QUEUE, symbol="choose", start=1), dict(action="read", paths=[QUEUE], path=TEST),
            dict(action="read", path="C:/relay/queue.py"), dict(action="read", path="relay\\queue.py"),
            dict(action="search", text=""), dict(action="list", path="."), dict(action=[]), {}, None,
            dict(action="read", path=QUEUE, symbol="\ud800"), dict(action="list", role="reviewer"),
        ):
            self.assertFalse(desk.act(bad)["ok"], repr(bad))
        self.assertEqual(desk.summary()["supplied"], {ASSIGNMENT: "full"})
        self.assertTrue(desk.act(dict(action="read", path=QUEUE))["ok"])

    def test_stale_entries_are_evicted_and_symbols_follow_edits(self):
        desk = start("E")
        desk.act(dict(action="read", paths=[QUEUE, SERVICE]))
        initial = desk.act(dict(action="brief"))
        self.assertEqual(set(initial["sources"]), {TEST})
        self.assertEqual(set(initial["already_supplied"]), {QUEUE, SERVICE})
        self.assertEqual(desk.act(dict(action="brief"))["sources"], {})
        source = '"""def fake(): pass"""\n\ndef new_choice():\n    pass\n'
        self.assertTrue(apply(desk, QUEUE, source)["ok"])
        self.assertNotIn(QUEUE, desk.summary()["supplied"])
        self.assertEqual(desk.act(dict(action="list"))["files"][QUEUE]["symbols"], ["new_choice"])
        self.assertFalse(desk.act(dict(action="read", path=QUEUE, symbol="choose"))["ok"])
        self.assertEqual(desk.act(dict(action="brief"))["sources"], {QUEUE: source})


class Revision(unittest.TestCase):
    def test_atomic_rejection_ordered_anchors_and_text_boundaries(self):
        desk = start()
        revision = desk.revision
        initial = desk.tree[QUEUE]
        ok = dict(path=QUEUE, text="aaa")
        for edit in (
            dict(path=QUEUE, before="aa", after="overlapping"),
            dict(path=QUEUE, before="", after="ambiguous"),
            dict(path=QUEUE, before="absent", after="stale"),
            dict(path=QUEUE, text="ok", after="extra"),
            dict(path=QUEUE, text=3), dict(path=QUEUE, text="\0"), dict(path=QUEUE, text="\ud800"),
            dict(path=QUEUE, text="µ" * repository.MAX_SOURCE),
            dict(path="relay/../relay/queue.py", text="q"), dict(path=ASSIGNMENT, text="q"),
            dict(path="relay/__main__.py", text="q"), dict(path=QUEUE, text=initial),
        ):
            result = desk.act(dict(action="patch", base=revision, edits=[ok, edit]))
            self.assertFalse(result["ok"], repr(edit)[:60])
            self.assertEqual(desk.revision, revision)
            self.assertEqual(desk.tree[QUEUE], initial)
        out = desk.act(dict(action="patch", base=revision, edits=[
            ok, dict(path=QUEUE, before="aaa", after="x = 1\n"), dict(path=TEST, text="import unittest\n")]))
        self.assertTrue(out["ok"])
        self.assertEqual(desk.tree[QUEUE], "x = 1\n")
        self.assertEqual(desk.revision, repository.tree_id(desk.tree))
        self.assertEqual(out["files"], [QUEUE, TEST])
        self.assertIn("+x = 1", desk.act(dict(action="diff"))["diff"])
        bad = desk.act(dict(action="patch", base=revision, edits=[ok]))
        self.assertEqual(bad["error_code"], "stale")
        self.assertEqual(desk.revision, out["revision"])

    def test_tree_envelope_rejects_whole_change(self):
        desk = start()
        out = desk.act(dict(action="patch", base=desk.revision, edits=[
            dict(path=p, text="z" * repository.MAX_SOURCE) for p in desk.ticket["scope"]]))
        self.assertEqual(out["error_code"], "size")
        self.assertEqual(desk.tree, desk.original.tree)

    def test_more_than_old_counts_and_single_patch_over_24_edits(self):
        desk = start()
        out = desk.act(dict(action="patch", base=desk.revision, edits=[
            dict(path=TEST, text=f"case = {i}\n") for i in range(30)]))
        self.assertTrue(out["ok"])
        for i in range(80):
            edit = apply(desk, TEST, f"next_case = {i}\n")
            self.assertTrue(edit["ok"])
            self.assertTrue(edit["substantive"])
            self.assertTrue(desk.act(dict(action="check"))["ok"])
            desk.events.clear()
        self.assertIsNone(desk.terminal)
        self.assertEqual(desk.summary()["changed"], [TEST])
        self.assertEqual(desk.tree[TEST], "next_case = 79\n")

    def test_lexical_feedback_reversal_and_repeated_nonprogress(self):
        desk = start("F")
        start_source = desk.tree[QUEUE]
        comment = apply(desk, QUEUE, start_source + "\n# note\n")
        self.assertFalse(comment["substantive"])
        reversal = apply(desk, QUEUE, start_source)
        self.assertTrue(reversal["reversed"])
        self.assertIn("intervention", reversal)
        self.assertEqual(desk.act(dict(action="diff"))["diff"], "")
        malformed = apply(desk, QUEUE, "x = (\n")
        self.assertIn(QUEUE, malformed["lexical_warnings"])
        self.assertIn(QUEUE, malformed["impact"]["incomplete"])
        self.assertFalse(malformed["check"]["executed"])
        corrected = apply(desk, QUEUE, "x = 1\n")
        self.assertTrue(corrected["ok"])
        self.assertEqual(corrected["lexical_warnings"], {})
        self.assertFalse(apply(desk, QUEUE, "x = 1\n")["ok"])
        self.assertIn("intervention", apply(desk, QUEUE, "x = 1\n"))
        self.assertIn("intervention", desk.act(dict(action="check")))

    def test_evidence_stays_on_one_revision_and_unavailable_allows_submission(self):
        desk = start(verify=lambda _: public())
        checked = desk.act(dict(action="check"))["check"]
        self.assertTrue(checked["passed"])
        apply(desk, QUEUE, "test_case = 1\n")
        self.assertIsNone(desk.summary()["check"])
        old = desk.act(dict(action="submit", revision=checked["revision"], handoff="Earlier evidence"))
        self.assertEqual(old["error_code"], "stale")
        for handoff in (None, " ", ["bad"], "\0"):
            self.assertFalse(desk.act(dict(action="submit", revision=desk.revision, handoff=handoff))["ok"])
        submit = desk.act(dict(action="submit", revision=desk.revision, handoff="No current checks"))
        self.assertIsNone(submit["check"])
        self.assertEqual(desk.terminal, "submitted")
        self.assertFalse(apply(desk, QUEUE, "x = 2\n")["ok"])
        self.assertEqual(desk.revision, submit["revision"])
        second = start("F")
        patch = apply(second, QUEUE, "x = 1\n")
        self.assertFalse(patch["check"]["executed"])
        out = second.act(dict(action="submit", revision=second.revision, handoff="No isolated execution"))
        self.assertTrue(out["ok"])
        self.assertIsNone(out["check"]["passed"])
        self.assertEqual(out["assessment"], "awaiting independent assessment")

    def test_only_public_signals_are_admitted_and_tree_is_never_executed(self):
        desk = start()
        rev = desk.revision
        for row in (
            None, dict(public(), reason="private detail"), dict(public(), secret="private"),
            dict(public(), reason="isolation unavailable"), dict(public(), reason="public application error"),
            dict(public(False, True), reason="candidate tests missing"),
            dict(public(), checks={"smoke": True, "hidden": True}),
            dict(public(), revision="stale"), dict(public(), checks={"smoke": True, "tests": 1}),
            dict(public(), passed=1), dict(public(), executed=False), dict(public(), passed=False),
        ):
            self.assertEqual(public_report(rev, row), unavailable(rev, "public check incomplete"))
        partial = dict(revision=rev, executed=True, passed=None, checks={"smoke": False, "tests": None},
                       reason="check interrupted")
        self.assertEqual(public_report(rev, partial), partial)
        def probe(tree):
            tree.clear()
            return public()
        desk.verify = probe
        self.assertTrue(desk.act(dict(action="check"))["check"]["passed"])
        self.assertEqual(repository.tree_id(desk.tree), rev)
        desk.verify = Mock(side_effect=OSError("journal failed"))
        with self.assertRaises(OSError):
            desk.act(dict(action="check"))
        deferred = start("F")
        out = apply(deferred, QUEUE, 'raise RuntimeError("must remain text")\n')
        self.assertTrue(out["ok"])
        self.assertFalse(out["check"]["executed"])


class Guidance(unittest.TestCase):
    def test_intake_and_on_demand_parity(self):
        for arm in "ABCD":
            desk = start(arm)
            self.assertFalse(desk.act(dict(action="plan"))["ok"])
            self.assertEqual([r["actor"] for r in desk.events], ["participant"])
        e, f = start("E"), start("F")
        self.assertEqual(e.summary()["policy"], "unchecked")
        self.assertEqual(f.summary()["policy"], "exclusive")
        automatic = f.opening()["automatic"]
        for key in ("policy", "brief", "plan"):
            result = e.act(dict(action=key))
            self.assertTrue(result.pop("ok"))
            result.pop("revision")
            self.assertEqual(result, automatic[key])
        self.assertEqual(automatic["policy"]["policy"], "exclusive")
        self.assertEqual(automatic["brief"]["source_bytes"], 3227)
        self.assertEqual(automatic["plan"]["inspect_in_order"], [[QUEUE], [SERVICE], [TEST]])
        self.assertTrue(all(r["actor"] == "controller" for r in f.events))
        self.assertTrue(all(r["actor"] == "participant" for r in e.events))
        self.assertEqual(e.events[-1]["duty"], "analyst")

    def test_architecture_and_changed_callers_include_removed_imports(self):
        desk = start("F", "L3-06")
        self.assertTrue(desk.opening()["automatic"]["plan"]["review"])
        edit = apply(desk, CONSUMER, "def consume(event):\n    return []\n")
        self.assertIn(CONSUMER, edit["plan"]["changed_path_checks"])
        self.assertEqual(edit["impact"]["import_changes"][CONSUMER]["removed"], [STORAGE])
        out = desk.act(dict(action="impact", paths=[STORAGE]))
        self.assertIn(CONSUMER, out["affected"])
        self.assertIn("tests/test_smoke.py", out["affected"])
        self.assertEqual(edit["plan"]["review"], [])
        edit = apply(desk, CONSUMER, "from . import service\nimport sqlite3\n")
        self.assertIn(SERVICE, edit["plan"]["cycles_or_dependants"])
        self.assertTrue(edit["plan"]["review"])

    def test_repeated_failures_regression_recovery_and_costs(self):
        probe = Mock(side_effect=[public(True, False), public(False, False), public()])
        desk = start("F", verify=probe)
        desk.events.clear()
        first = apply(desk, QUEUE, "a = 1\n")
        self.assertEqual(first["reflect"]["failed"], ["tests"])
        self.assertEqual([r["action"] for r in desk.events], ["patch", "check", "impact", "plan", "reflect"])
        self.assertEqual(desk.events[0]["actor"], "participant")
        self.assertTrue(all(e["actor"] == "controller" for e in desk.events[1:]))
        second = apply(desk, TEST, "b = 2\n")
        self.assertEqual(second["reflect"]["persistent"], ["tests"])
        self.assertEqual(second["reflect"]["regressions"], ["smoke"])
        third = apply(desk, TEST, "c = 3\n")
        self.assertEqual(third["reflect"]["recovered"], ["smoke", "tests"])
        self.assertEqual(third["check"]["revision"], desk.revision)
        self.assertEqual(third["reflect"]["prior_revision"], second["revision"])
        self.assertEqual(probe.call_count, 3)
        for entry in desk.events:
            self.assertGreater(entry["context_bytes"], 0)
            self.assertGreaterEqual(entry["elapsed_ns"], 0)
            self.assertNotIn("sources", entry)

    def test_manual_exploration_automatic_selection_and_withholding(self):
        def probe(tree):
            return public(tests=tree[TEST] == "case = 9\n")
        e, f = start("E", verify=probe), start("F", verify=probe)
        initial = e.revision
        options = [dict(base=initial, edits=[dict(path=TEST, text=f"case = {i}\n")]) for i in range(10)]
        out = e.act(dict(action="explore", options=options, pick=2))
        self.assertEqual(out["selected"], 9)
        self.assertEqual(e.revision, initial)
        e.events.clear()
        out = e.act(dict(action="patch", options=options, pick=2))
        self.assertEqual(out["selected_by"], "participant")
        self.assertEqual(e.tree[TEST], "case = 2\n")
        self.assertEqual([e["action"] for e in e.events], ["patch"])
        auto = f.act(dict(action="patch", options=options, pick=2))
        self.assertEqual(auto["selected_by"], "controller")
        self.assertEqual(f.tree[TEST], "case = 9\n")
        self.assertEqual(len([e for e in f.events if e["action"] == "check"]), 10)
        self.assertTrue(auto["check"]["passed"])
        fresh = start("F")
        withheld = fresh.act(dict(action="patch", options=options, pick=2))
        self.assertTrue(withheld["comparison"]["selection_withheld"])
        self.assertEqual(withheld["selected_by"], "participant")
        self.assertEqual(fresh.revision, e.revision)

    def test_branch_validation_before_checks_and_duplicate_reuse(self):
        probe = Mock(return_value=public())
        desk = start("F", verify=probe)
        opt = dict(base=desk.revision, edits=[dict(path=QUEUE, text="q = 42\n")])
        bad = desk.act(dict(action="patch", options=[opt, dict(opt, base="old")]))
        self.assertFalse(bad["ok"])
        probe.assert_not_called()
        same = desk.act(dict(action="patch", options=[opt, opt], pick=1))
        self.assertEqual(same["selected"], 1)
        probe.assert_called_once()


if __name__ == "__main__":
    unittest.main()

