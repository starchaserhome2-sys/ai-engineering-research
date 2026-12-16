"""Regression cases for circulation across branches."""
import unittest

from relay import allocate, deliver, open_db, seed, snapshot, Interrupted, notifications


class Branches(unittest.TestCase):
    def setUp(self):
        self.db = open_db()
        self.addCleanup(self.db.close)

    def test_at_expiry_move_to_the_next_hold(self):
        seed(self.db, [(8, 2)], [
            (23, 8, 5, 2, 1, None, 9),
            (24, 8, 6, 4, 3, None, 10),
        ])
        self.assertEqual(allocate(self.db, 9), [[8, 24, 6, 2, 4]])
        self.assertEqual(snapshot(self.db)["transfers"], [[8, 2, 4]])

    def test_tie_cancelled_at_zero_and_future_request(self):
        seed(self.db, [(7, 6)], [
            (3, 7, 103, 4, 4, None, None),
            (1, 7, 101, 4, 0, 0, None),
            (2, 7, 102, 6, 4, None, None),
            (4, 7, 104, 4, 5, None, None),
        ])
        self.assertEqual(allocate(self.db, 4), [[7, 2, 102, 6, 6]])
        self.assertEqual(snapshot(self.db)["transfers"], [])
