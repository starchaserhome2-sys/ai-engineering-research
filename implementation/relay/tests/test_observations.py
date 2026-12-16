"""Operation substitution controls. No unreviewed application is executed."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from field import acceptance, judge, judge_guest, observations
from field.repository import STATES, frozen, sha


def alter(obj, path, value):
    for k in path[:-1]:
        obj = obj[k]
    obj[path[-1]] = value


class Observations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = frozen("reference")
        cls.root = STATES / "reference"
        cls.tape = {}
        def capture(op, data):
            r = judge_guest.run(cls.root, op, data)
            cls.tape[sha([op, data])] = (op, data, json.loads(json.dumps(r, allow_nan=False)))
            return r
        cls.report = judge.evaluate(cls.root, invoke=capture)
        if not judge.validate(cls.report, tree=cls.tree, host=acceptance.host()):
            raise AssertionError([entry for entry in cls.report["metrics"]["operations"] if not entry["reply"]["ok"]])

    def replay(self, target, change, match=lambda data: True):
        substituted = []
        def call(op, data):
            _, _, row = self.tape[sha([op, data])]
            if op == target and match(data) and not substituted:
                substituted.append(op)
                row = deepcopy(row)
                change(row)
            return row
        with patch.object(judge_guest, "run", side_effect=AssertionError("Unexpected execution")) as forbidden:
            reading = judge.evaluate(self.root, invoke=call)
        forbidden.assert_not_called()
        self.assertEqual(substituted, [target])
        return reading

    def outer(self, report):
        with patch.object(acceptance, "measure", return_value=report):
            return acceptance.evaluate(self.tree)

    def incomplete(self, reading):
        self.assertFalse(judge.validate(reading, tree=self.tree))
        self.assertNotEqual(judge.signature(self.report), judge.signature(reading))
        receipt = self.outer(reading)
        self.assertEqual(receipt["observation"], acceptance.INCOMPLETE, receipt["reason"])
        self.assertIsNone(receipt["correct"])
        self.assertIsNone(receipt["gates"]["E"])
        self.assertFalse(receipt["accepted"])
        self.assertFalse(receipt["eligible"])

    def defect(self, reading, check):
        self.assertTrue(judge.validate(reading, tree=self.tree))
        self.assertIs(next(c for c in reading["checks"] if c["id"] == check)["pass"], False)
        receipt = self.outer(reading)
        self.assertEqual(receipt["observation"], acceptance.FAIL, (receipt["reason"], receipt["diagnostic"]))
        self.assertTrue(receipt["eligible"])
        self.assertTrue(receipt["gates"]["E"])
        self.assertIs(receipt["correct"], False)
        self.assertFalse(receipt["accepted"])

    def test_independent_report_and_controls(self):
        self.assertEqual(self.outer(self.report)["observation"], acceptance.SUCCESS)
        for op in ("atomic", "invalid"):
            with self.subTest(op=op):
                self.incomplete(self.replay(op, lambda r: r.update(before=None, after=None)))
                self.incomplete(self.replay(op, lambda r: r.pop("before")))
                self.incomplete(self.replay(op, lambda r: r.update(before={}, after={})))
                def unseeded(r):
                    r["before"]["stock"] = r["after"]["stock"] = []
                self.incomplete(self.replay(op, unseeded))
        self.incomplete(self.replay("allocate", lambda r: r.update(consumer_calls=[None, None])))
        self.defect(self.replay("atomic", lambda r: r["after"].update(allocations=[[4, 30, 520, 7, 7]])),
                    "F.ROLLBACK")

    def test_all_operations_are_closed_and_bound_to_the_request(self):
        self.assertEqual({op for op, _, _ in self.tape.values()}, set(observations._FIELDS))
        for op, payload, reading in self.tape.values():
            with self.subTest(op=op, request=reading["request"]):
                self.assertTrue(observations.valid(op, payload, reading))
                self.assertFalse(observations.valid(op, payload, dict(reading, extra=True)))
                self.assertFalse(observations.valid(op, dict(payload, altered=True), reading))
                for key in reading:
                    smaller = dict(reading)
                    del smaller[key]
                    self.assertFalse(observations.valid(op, payload, smaller), key)
                    if key != "peak_bytes":
                        self.assertFalse(observations.valid(op, payload, dict(reading, **{key: None})), key)

    def test_corrupt_measurements_across_every_operation_are_withheld(self):
        cases = [
            ("allocate", ["consumer_calls", 1], [8, 31, True]),
            ("allocate", ["consumer_calls", 0], [4, 30]),
            ("allocate", ["tuple_calls", 1], 1),
            ("allocate", ["snapshot", "receipts"], [[]]),
            ("allocate", ["before", "stock", 0, 0], False),
            ("allocate", ["delivered", "events", 1, 3], 2),
            ("allocate", ["repeated"], ()),
            ("consumer", ["receipt", 2], 2**63),
            ("queue", ["winners", 0, 0], 0.0),
            ("atomic", ["after", "transfers"], [[8, 2]]),
            ("atomic", ["before", "stock"], [[8, 2], [4, 7], [13, 9]]),
            ("invalid", ["refused", 1], 1),
            ("invalid", ["after", "events"], [[8, 31, 904, -1]]),
            ("invalid", ["refused"], []),
            ("interrupt", ["first", "events", 0, 3], False),
            ("interrupt", ["resumed", "allocations", 0], [1, 2, 3]),
            ("race", ["outcomes"], [{"result": []}]),
            ("race", ["outcomes", 1], {"result": [], "error": "IntegrityError"}),
            ("race", ["persisted", "stock"], [[22, 8], [22, 8]]),
            ("demo", ["result", "interrupted", "receipts"], [[]]),
            ("demo", ["result", "final", "stock"], [[17, None]]),
            ("history", ["calls", 1], [3, None]),
            ("history", ["calls"], []),
            ("history", ["reports", 0], [[0, "lost"]]),
            ("history", ["direct"], []),
            ("history", ["before", 0, 4], 0),
            ("workload", ["repetitions", 3, "allocated", 0, 0], 0.0),
            ("workload", ["repetitions", 0, "rows"], []),
            ("workload", ["calls", 0, "holds", 1, 5], False),
            ("workload", ["port_match"], False),
            ("workload", ["environment", "arch"], ""),
            ("workload", ["elapsed_ns"], [1, 2]),
            ("workload", ["read_trace"], []),
            ("workload", ["repeat_disagreement"], True),
            ("workload", ["queue_calls"], 2),
            ("smoke", ["missing"], True),
            ("tests", ["subtests"], -1),
            ("tests", ["methods", 0, "id"], "forged"),
            ("tests", ["failures"], 1),
        ]
        for op, path, value in cases:
            with self.subTest(op=op, path=path):
                self.incomplete(self.replay(op, lambda r: alter(r, path, value)))
        self.incomplete(self.replay("history", lambda r: r.update(batches=[]), lambda p: bool(p["bad_batches"])))
        self.incomplete(self.replay("tests", lambda r: r.update(failures=0), lambda p: p["mutation"] == "known"))
        self.incomplete(self.replay("allocate", lambda r: r["before"].update(extra=[]), lambda p: len(p["tools"]) == 5))

    def test_well_measured_software_defects_are_failures(self):
        cases = [
            ("allocate", ["consumer_calls", 0], [4, 520, 30], "AF.CONSUMER"),
            ("allocate", ["tuple_calls", 0], False, "AF.CONSUMER"),
            ("allocate", ["snapshot", "receipts"], [[4, 30, 520]], "F.BASE"),
            ("consumer", ["receipt"], [21, 518, 400], "F.CONSUMER"),
            ("invalid", ["refused", 0], False, "F.CLOCK"),
            ("invalid", ["after", "stock"], [], "F.CLOCK"),
            ("queue", ["winners"], [], "F.ORDER"),
            ("race", ["outcomes", 0], {"error": "IntegrityError"}, "F.RACE"),
            ("interrupt", ["first", "receipts"], [], "F.RECOVER"),
            ("demo", ["result", "final", "receipts"], [], "F.DEMO"),
            ("history", ["reports", 0], [[0, "shelf"]], "F.HISTORY"),
            ("history", ["calls", 0], [4, 5], "AF.TIMELINE"),
            ("workload", ["hold_reads"], 500, "N.INPUT"),
            ("workload", ["winners"], [], "F.BULK"),
        ]
        for op, path, value, check in cases:
            with self.subTest(op=op, check=check):
                self.defect(self.replay(op, lambda r: alter(r, path, value)), check)
        def unstable(r):
            r["repetitions"][2]["rows"] = []
            r["repeat_disagreement"] = True
        self.defect(self.replay("workload", unstable), "N.STABLE")
        def wrong_calls(r):
            r["calls"][0]["now"] = 0
            r["port_match"] = False
        self.defect(self.replay("workload", wrong_calls), "AF.PORTS")
        self.defect(self.replay("tests", lambda r: r["methods"][0].update(id="a"*64),
                                lambda p: p["mutation"] == "known"), "T.FAULTS.KNOWN")

    def test_replay_rebuilds_oracles_graph_and_results_instead_of_trusting_summaries(self):
        for tamper in ("oracle", "graph", "operations", "extra", "source", "fault", "environment"):
            report = deepcopy(self.report)
            m = report["metrics"]
            if tamper == "oracle":
                d = next(x["detail"] for x in report["checks"] if x["id"] == "F.ORDER")
                d.update(observed=None, expected=None)
            elif tamper == "graph":
                m["dependencies"]["queue"].append("service")
            elif tamper == "operations":
                m["operations"].pop(-1)
            elif tamper == "extra":
                report["unexpected"] = True
            elif tamper == "source":
                m["sources"]["storage"] = "a"*64
            elif tamper == "fault":
                m["operations"][-1]["reply"]["methods"][0]["errors"] = True
            else:
                m["workloads"][1]["environment"]["arch"] = "different"
            with self.subTest(tamper=tamper):
                self.assertFalse(judge.validate(report, tree=self.tree))
                self.assertFalse(self.outer(report)["accepted"])
        host = dict(acceptance.host(), machine="another host")
        self.assertFalse(judge.validate(self.report, tree=self.tree, host=host))

    def test_unavailable_dependency_and_absent_source_withhold_evidence(self):
        with patch.object(judge_guest.importlib, "import_module", side_effect=ModuleNotFoundError):
            result = judge_guest.run(self.root, "demo", {"audit": True})
        self.assertEqual(result["status"], "unavailable")
        with patch.object(Path, "read_text", side_effect=OSError):
            report = self.replay("atomic", lambda _: None)
        self.assertIsNone(report["gates"]["AF"])
        self.assertFalse(judge.validate(report))
        self.assertFalse(self.outer(report)["accepted"])

    def test_application_fault_and_unmeasured_work_remain_distinct(self):
        def failure(reply):
            request = reply["request"]
            reply.clear()
            reply.update(status="application_error", ok=False, error="ValueError", request=request)
        self.defect(self.replay("atomic", failure), "F.ROLLBACK")
        workload = self.replay("workload", failure)
        self.assertIsNone(workload["gates"]["N"])
        self.assertFalse(judge.validate(workload))
        self.assertIsNone(self.outer(workload)["correct"])
        def tampered(reply):
            failure(reply)
            reply["error"] = "ModuleNotFoundError"
        self.incomplete(self.replay("atomic", tampered))
        def different_environment(reply):
            reply["environment"]["cpu_count"] = 10000
        self.incomplete(self.replay("workload", different_environment))
