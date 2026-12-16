"""Focused startup controls. No provider, historical release writes or live adapter."""
import unittest
from unittest.mock import patch

from field import sql_clock as clock


class Clock(unittest.TestCase):
    def test_frozen_worker_and_ordinary_pair(self):
        worker = clock._worker()
        self.assertEqual((worker.WORK_BUDGET,worker.MAX_OUTPUT_ROWS,worker.SQLITE_HEAP),
                         (3_000_000,128,8<<20))
        before = clock.trial("original")
        after = clock.trial("split")
        for outcome in (before,after):
            self.assertEqual(outcome["status"],"verified success",outcome)
            self.assertEqual(outcome["observed"],[[7]])
            self.assertEqual(len(outcome["query_samples_ns"]),1)
        self.assertEqual(before["steps"],after["steps"])
        self.assertTrue(after["request_released"])
        self.assertGreater(after["startup_ns"],0)
        self.assertGreater(after["execution_ns"],0)

    def test_no_release_until_ready(self):
        outcome = clock.trial("split","before",startup=0.05)
        self.assertEqual(outcome["timeout_phase"],"startup")
        self.assertFalse(outcome["request_released"])
        self.assertEqual(outcome["status"],"evaluation unavailable")
        self.assertNotIn("query_samples_ns",outcome)

    def test_execution_still_bounded(self):
        outcome = clock.trial("split","after",execution=0.1)
        self.assertEqual(outcome["timeout_phase"],"execution")
        self.assertTrue(outcome["request_released"])
        self.assertEqual(outcome["status"],"evaluation unavailable")
        self.assertNotIn("steps",outcome)

    def test_no_limit_increase_or_malformed_response(self):
        with self.assertRaises(ValueError):
            clock.trial("split",execution=5.01)
        with self.assertRaises(ValueError):
            clock.trial("split",startup=12.01)
        worker=clock._worker()
        self.assertEqual(clock._classify(worker,[])["status"],"unverified evidence")
        with patch.object(clock,"PIN","0"*64):
            self.assertEqual(clock.trial("split")["status"],"unverified evidence")

    def test_ordinary_outage_is_not_an_expected_negative(self):
        with patch.object(clock,"trial",side_effect=lambda a,b:dict(
                clock=a,delay=b,status="evaluation unavailable",reason="worker_failure")) as call:
            out=clock.experiment()
        self.assertEqual(out["exit"],3)
        self.assertEqual(call.call_count,len(out["runs"]))
        self.assertEqual(len(out["runs"]),9)
        self.assertIsNone(out["ordinary_total_ns"]["original"])
        self.assertIsNone(out["ordinary_total_ns"]["split"])
