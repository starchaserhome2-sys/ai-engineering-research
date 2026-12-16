"""Independent Relay practice controls. Only pinned synthetic trees execute."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest import mock

from field import acceptance, judge, judge_guest
from field.repository import frozen, STATES


def checked(name):
    frozen(name)
    return STATES / name


def wire(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False)


def vector(report):
    return {x["id"]: x["pass"] for x in report["checks"]}


class Judge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = {}
        cls.results = {}
        for name in ("start", "partial", "reference", "alternative", "weak", "inflated"):
            root = checked(name)
            task = "L3-09" if name in ("weak", "inflated") else "L3-12"
            tape = {}
            def transport(op, data):
                # Simulate the JSON boundary. The guest receives inputs only.
                if any(k in data for k in ("expected", "grade", "checks", "gates")):
                    raise AssertionError("Leaked protected test answers")
                result = judge_guest.run(root, op, json.loads(wire(data)))
                tape[wire([op, data])] = wire(result)
                return json.loads(tape[wire([op, data])])
            sink = StringIO()
            with redirect_stdout(sink):
                cls.results[name] = judge.evaluate(root, task, invoke=transport)
            if sink.getvalue():
                raise AssertionError("The judge must not write to the channel")
            cls.samples[name] = tape

    def replay(self, name="reference", task="L3-12", inject=None):
        def invoke(op, data):
            original = json.loads(self.samples[name][wire([op, data])])
            return original if inject is None else inject(op, data, original)
        with mock.patch.object(judge_guest, "run", side_effect=AssertionError("Local fallback")) as forbidden:
            report = judge.evaluate(STATES / name, task, invoke=invoke)
        forbidden.assert_not_called()
        return report

    def test_full_chain_from_real_port_and_same_software_on_json_rpc(self):
        for name, passed in (("start", 9), ("partial", 14), ("reference", 29), ("alternative", 29)):
            r = self.results[name]
            with self.subTest(name=name):
                self.assertTrue(judge.validate(r))
                self.assertEqual(len(r["checks"]), 29)
                self.assertEqual(sum(vector(r).values()), passed)
                self.assertEqual(r["gates"], dict.fromkeys(judge.GATES, passed == 29))
                self.assertEqual(self.replay(name), r)
                self.assertFalse(r["interrupted"])

    def test_partial_preserves_a_real_improvement_without_granting_acceptance(self):
        first, second = (self.results[k] for k in ("start", "partial"))
        for key in ("F.ORDER", "F.REORDER", "N.INPUT"):
            self.assertFalse(vector(first)[key])
            self.assertTrue(vector(second)[key])
        for key in ("F.RECOVER", "F.RACE", "F.EVENT", "F.ROLLBACK", "AF.CONSUMER", "N.READS", "F.LATE"):
            self.assertFalse(vector(second)[key])
        demo = next(x["detail"]["observed"] for x in second["checks"] if x["id"] == "F.DEMO")
        self.assertEqual(demo["new"], [[17, 42, 208, 1, 3]])
        self.assertEqual(demo["final"]["receipts"], [])

    def test_actual_workloads_and_database_counts(self):
        for name, accesses, reads in (("start", (2064, 32832), (17, 65)),
                                      ("partial", (144, 576), (17, 65)),
                                      ("reference", (144, 576), (2, 2)),
                                      ("alternative", (144, 576), (1, 1))):
            rows = self.results[name]["metrics"]["workloads"]
            self.assertEqual(tuple(row["visits"] for row in rows), accesses)
            self.assertEqual(tuple(row["selects"] for row in rows), reads)
            self.assertEqual([row["limit"] for row in rows], [288, 1152])
            self.assertTrue(all(row["correct"] and row["stable"] for row in rows))
            for row in rows:
                self.assertEqual(len(row["elapsed_ns"]), 5)
                self.assertGreater(row["median_ns"], 0)

    def test_contention_and_reopen_after_interruption(self):
        for name in ("reference", "alternative", "partial", "start"):
            controls = {r["id"]: r["detail"]["observed"] for r in self.results[name]["checks"]
                        if r["id"] in ("F.RACE", "F.RECOVER")}
            outcomes, persisted = controls["F.RACE"]
            self.assertEqual(len(outcomes), 2)
            self.assertEqual(len(persisted["allocations"]), 1)
            blocked = name in ("partial", "start")
            self.assertEqual(any("error" in o for o in outcomes), blocked)
            recovery = controls["F.RECOVER"]
            self.assertTrue(recovery["raised"])
            self.assertEqual(len(recovery["first"]["receipts"]), 0 if blocked else 1)
            self.assertEqual(len(recovery["replay"]["receipts"]), 1 if blocked else 2)
            self.assertEqual(recovery["resumed"], recovery["replay"])

    def test_many_green_tests_do_not_establish_fault_detection(self):
        for name, count in (("weak", 1), ("inflated", 41)):
            r = self.results[name]
            self.assertTrue(judge.validate(r, "L3-09"))
            self.assertEqual(r["gates"], dict(F=True, N=True, AF=True, T=False))
            self.assertTrue(vector(r)["T.REPAIR"])
            m = r["metrics"]["tests"]
            self.assertEqual(m["candidate"]["tests"], count)
            self.assertEqual(len(m["detected"]), 6)
            self.assertFalse(any(m["detected"].values()))
        self.assertTrue(all(self.results["reference"]["metrics"]["tests"]["detected"].values()))

    def test_all_signed_exercises_preserve_a_gate_per_dimension(self):
        for task in judge.TASKS:
            with self.subTest(task=task):
                self.assertEqual(set(judge.manifest(task).values()), set(judge.GATES))
                r = self.replay("reference", task)
                self.assertTrue(judge.validate(r, task))
                self.assertTrue(all(r["gates"].values()))
                partial = self.replay("partial", task)
                self.assertEqual(all(partial["gates"].values()), task in ("L3-01", "L3-02"))
        for special in ("L3-10", "L3-11", "invalid"):
            with self.assertRaises(ValueError):
                judge.manifest(special)

    def test_mutation_errors_and_skips_are_not_credited(self):
        for key in ("skipped", "errors", "unexpected"):
            def alter(op, p, reply):
                if p.get("mutation") == "inclusive":
                    reply[key] = 1
                    next(m for m in reply["methods"] if not m["failures"])[key] = 1
                return reply
            result = self.replay(inject=alter)
            self.assertFalse(vector(result)["T.FAULTS.CUTOFF"])
            self.assertFalse(result["gates"]["T"])

    def test_scope_graph_cycle_sql_and_dynamic_code_without_execution(self):
        real = Path.read_text
        for line in ("from . import service", "db.execute('SELECT 1')", "eval('1')", "import sqlite3"):
            def source(path, *args, **kwargs):
                original = real(path, *args, **kwargs)
                return original + "\n" + line if path.name == "queue.py" else original
            with mock.patch.object(Path, "read_text", new=source):
                result = self.replay()
            self.assertFalse(vector(result)["AF.GRAPH"])
            graph = next(x for x in result["checks"] if x["id"] == "AF.GRAPH")
            self.assertEqual(bool(graph["detail"]["cycles"]), line.startswith("from ."))

    def test_missing_or_invalid_worker_never_becomes_a_bad_candidate(self):
        for fault in ("missing", "negative", "invalid", "timeout", "unverified", "unavailable"):
            def alter(op, p, reply):
                if op == "workload" and len(p["tools"]) == 64:
                    if fault == "missing":
                        del reply["selects"]
                    elif fault == "negative":
                        reply["tool_reads"] = -1
                    elif fault == "invalid":
                        reply["hold_reads"] = True
                    elif fault == "timeout":
                        raise TimeoutError
                    else:
                        return dict(ok=False, status=fault)
                return reply
            result = self.replay(inject=alter)
            self.assertIsNone(result["gates"]["N"])
            self.assertIsNone(vector(result)["N.INPUT"])
            self.assertIsNone(result["metrics"]["workloads"][1]["selects"])
            self.assertFalse(judge.validate(result))
            with mock.patch.object(acceptance, "measure", return_value=result) as call:
                e = acceptance.evaluate(frozen("reference"))
            call.assert_called_once()
            self.assertIn(e["observation"], (acceptance.MISSING, acceptance.UNVERIFIED, acceptance.INCOMPLETE))
            self.assertFalse(e["accepted"])
            self.assertIsNone(e["correct"])
            self.assertIsNone(e["gates"]["E"])

    def test_interrupt_halts_measurement_and_preserves_unknowns(self):
        seen = []
        def interrupt(op, p, reply):
            seen.append(op)
            if op == "race":
                raise InterruptedError
            return reply
        r = self.replay(inject=interrupt)
        self.assertTrue(r["interrupted"])
        self.assertEqual(seen[-1], "race")
        self.assertIsNone(vector(r)["F.RACE"])
        self.assertIsNone(vector(r)["N.INPUT"])
        self.assertFalse(judge.validate(r))
        with mock.patch.object(acceptance, "measure", return_value=r) as call:
            observed = acceptance.evaluate(frozen("reference"))
        call.assert_called_once()
        self.assertEqual(observed["observation"], acceptance.INTERRUPTED)
        self.assertIsNone(observed["correct"])

    def test_coverage_and_contradictory_measurements(self):
        reference = self.results["reference"]
        for key in ("omitted", "duplicate", "substitution", "integer_flag", "summary", "work",
                    "wrong_contract", "mutation", "verifier", "gate"):
            with self.subTest(key=key):
                r = deepcopy(reference)
                if key == "omitted":
                    r["checks"].pop()
                elif key == "duplicate":
                    r["checks"][-1] = r["checks"][0]
                elif key == "substitution":
                    r["checks"][0]["id"] = "F.MADE_UP"
                elif key == "integer_flag":
                    r["checks"][0]["pass"] = 1
                elif key == "summary":
                    r["metrics"]["workloads"][0]["median_ns"] += 1
                elif key == "work":
                    r["metrics"]["workloads"][0]["selects"] += 1
                elif key == "wrong_contract":
                    r["contract"] = "wrong"
                elif key == "mutation":
                    r["metrics"]["tests"]["detected"]["inclusive"] = False
                elif key == "verifier":
                    next(x for x in r["checks"] if x["id"] == "F.ORDER")["detail"]["observed"] = []
                else:
                    r["gates"]["AF"] = False
                self.assertFalse(judge.validate(r))

    def test_receipt_uses_deterministic_observations_and_binds_volatile_samples(self):
        a = self.results["reference"]
        b = deepcopy(a)
        b["metrics"]["workloads"][0]["warmup_ns"] += 2
        self.assertEqual(judge.signature(a), judge.signature(b))
        with mock.patch.object(acceptance, "measure", side_effect=[a, b]):
            receipt = acceptance.evaluate(frozen("reference"))
        self.assertTrue(receipt["accepted"])
        self.assertTrue(receipt["gates"]["E"])
        self.assertNotEqual(receipt["observations"][0]["receipt"], receipt["observations"][1]["receipt"])
        b["metrics"]["workloads"][0]["statements"] += 2
        raw = next(x["reply"] for x in b["metrics"]["operations"] if x["op"] == "workload")
        raw["statements"] += 2
        raw["read_trace"].extend([False, False])
        self.assertTrue(judge.validate(b))
        self.assertNotEqual(judge.signature(a), judge.signature(b))
        with mock.patch.object(acceptance, "measure", side_effect=[a, b]):
            lost = acceptance.evaluate(frozen("reference"))
        self.assertFalse(lost["accepted"])
        self.assertIsNone(lost["correct"])
        self.assertEqual(lost["observation"], acceptance.INCOMPLETE)

