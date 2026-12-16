"""Existing checks used at one branch."""
import unittest

from relay import allocate, deliver, open_db, seed, snapshot


class LocalDesk(unittest.TestCase):
    def setUp(self):
        self.db = open_db()
        self.addCleanup(self.db.close)

    def test_empty(self):
        self.assertEqual(allocate(self.db, 0), [])
        deliver(self.db)
        self.assertEqual(snapshot(self.db)["receipts"], [])

    def test_local_collection(self):
        seed(self.db, [(7, 3)], [(9, 7, 81, 3, 2, None, 50)])
        self.assertEqual(allocate(self.db, 10), [[7, 9, 81, 3, 3]])
        deliver(self.db)
        self.assertEqual(snapshot(self.db)["receipts"], [[7, 9, 81]])
        self.assertEqual(snapshot(self.db)["transfers"], [])

    def test_no_automatic_second_collection(self):
        seed(self.db, [(7, 3)], [(9, 7, 81, 3, 2, None, 50)])
        allocate(self.db, 10)
        self.assertEqual(allocate(self.db, 11), [])
        deliver(self.db)
        deliver(self.db)
        self.assertEqual(len(snapshot(self.db)["receipts"]), 1)
