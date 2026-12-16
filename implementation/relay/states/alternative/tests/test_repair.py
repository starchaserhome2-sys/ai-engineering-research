"""Regression cases for circulation across branches."""
import unittest

from relay import allocate, deliver, open_db, seed, snapshot, Interrupted, notifications, ingest, history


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

    def test_existing_consumer_reads_the_published_event(self):
        seed(self.db, [(12, 3)], [(17, 12, 800, 5, 4, None, None)])
        allocate(self.db, 10)
        event = snapshot(self.db)["events"][0]
        self.assertEqual(event, [12, 17, 800, 0])
        self.assertEqual(notifications.consume(tuple(event[:3])), [12, 17, 800])

    def test_resume_after_receipt_and_before_acknowledgement(self):
        seed(self.db, [(3, 4), (4, 4)], [
            (80, 3, 11, 4, 1, None, None),
            (81, 4, 12, 5, 2, None, None),
        ])
        allocate(self.db, 2)
        with self.assertRaises(Interrupted):
            deliver(self.db, interrupt=True)
        partial = snapshot(self.db)
        self.assertEqual(partial["receipts"], [[3, 80, 11]])
        self.assertEqual(partial["events"], [[3, 80, 11, 0], [4, 81, 12, 0]])
        deliver(self.db)
        resumed = snapshot(self.db)
        self.assertEqual(resumed["receipts"], [[3, 80, 11], [4, 81, 12]])
        self.assertEqual(resumed["events"], [[3, 80, 11, 1], [4, 81, 12, 1]])
        deliver(self.db)
        self.assertEqual(snapshot(self.db), resumed)

    def test_second_attempt_claims_nothing(self):
        seed(self.db, [(7, 3)], [(14, 7, 90, 2, 5, None, 18)])
        self.assertEqual(allocate(self.db, 6), [[7, 14, 90, 3, 2]])
        before = snapshot(self.db)
        self.assertEqual(allocate(self.db, 6), [])
        self.assertEqual(snapshot(self.db), before)

    def test_report_distinguishes_effective_and_knowledge_cutoffs(self):
        ingest(self.db, [
            (90, 2, 4, 4, "shelf"),
            (33, 2, 6, 11, "loan"),
            (35, 2, 6, 14, "repair"),
            (18, 5, 21, 9, "transfer"),
        ])
        self.assertEqual(history(self.db, 6, 10), [[2, "shelf"]])
        self.assertEqual(history(self.db, 6, 11), [[2, "loan"]])
        self.assertEqual(history(self.db, 7, 14), [[2, "repair"]])
        self.assertEqual(history(self.db, 21, 14), [[2, "repair"], [5, "transfer"]])

    def test_conflict_in_later_row_undoes_whole_batch(self):
        first = (8, 1, 4, 4, "loan")
        ingest(self.db, [first, first])
        with self.assertRaises(ValueError):
            ingest(self.db, [(9, 2, 4, 4, "shelf"), (8, 1, 4, 4, "repair")])
        self.assertEqual(history(self.db, 5, 5), [[1, "loan"]])
