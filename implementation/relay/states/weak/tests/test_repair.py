"""A branch ramp-up check. Extend this suite for the new issue."""
import unittest

from relay import allocate, deliver, open_db, seed, snapshot


class Branches(unittest.TestCase):
    def test_branch_runs(self):
        for branch in range(20):
            with self.subTest(branch=branch):
                db = open_db()
                try:
                    seed(db, [(7, branch)], [(9, 7, 81, branch, 2, None, 50)])
                    self.assertIsInstance(allocate(db, 10), list)
                    deliver(db)
                    self.assertEqual(len(snapshot(db)["receipts"]), 1)
                finally:
                    db.close()
