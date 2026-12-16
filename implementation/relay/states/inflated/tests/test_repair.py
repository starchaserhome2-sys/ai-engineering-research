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


class MoreBranches(unittest.TestCase):
    def test_branch_0(self):
        db = open_db()
        try:
            seed(db, [(0, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_1(self):
        db = open_db()
        try:
            seed(db, [(1, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_2(self):
        db = open_db()
        try:
            seed(db, [(2, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_3(self):
        db = open_db()
        try:
            seed(db, [(3, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_4(self):
        db = open_db()
        try:
            seed(db, [(4, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_5(self):
        db = open_db()
        try:
            seed(db, [(5, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_6(self):
        db = open_db()
        try:
            seed(db, [(6, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_7(self):
        db = open_db()
        try:
            seed(db, [(7, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_8(self):
        db = open_db()
        try:
            seed(db, [(8, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_9(self):
        db = open_db()
        try:
            seed(db, [(9, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_10(self):
        db = open_db()
        try:
            seed(db, [(10, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_11(self):
        db = open_db()
        try:
            seed(db, [(11, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_12(self):
        db = open_db()
        try:
            seed(db, [(12, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_13(self):
        db = open_db()
        try:
            seed(db, [(13, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_14(self):
        db = open_db()
        try:
            seed(db, [(14, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_15(self):
        db = open_db()
        try:
            seed(db, [(15, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_16(self):
        db = open_db()
        try:
            seed(db, [(16, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_17(self):
        db = open_db()
        try:
            seed(db, [(17, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_18(self):
        db = open_db()
        try:
            seed(db, [(18, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_19(self):
        db = open_db()
        try:
            seed(db, [(19, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_20(self):
        db = open_db()
        try:
            seed(db, [(20, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_21(self):
        db = open_db()
        try:
            seed(db, [(21, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_22(self):
        db = open_db()
        try:
            seed(db, [(22, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_23(self):
        db = open_db()
        try:
            seed(db, [(23, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_24(self):
        db = open_db()
        try:
            seed(db, [(24, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_25(self):
        db = open_db()
        try:
            seed(db, [(25, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_26(self):
        db = open_db()
        try:
            seed(db, [(26, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_27(self):
        db = open_db()
        try:
            seed(db, [(27, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_28(self):
        db = open_db()
        try:
            seed(db, [(28, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_29(self):
        db = open_db()
        try:
            seed(db, [(29, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_30(self):
        db = open_db()
        try:
            seed(db, [(30, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_31(self):
        db = open_db()
        try:
            seed(db, [(31, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_32(self):
        db = open_db()
        try:
            seed(db, [(32, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_33(self):
        db = open_db()
        try:
            seed(db, [(33, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_34(self):
        db = open_db()
        try:
            seed(db, [(34, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_35(self):
        db = open_db()
        try:
            seed(db, [(35, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_36(self):
        db = open_db()
        try:
            seed(db, [(36, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_37(self):
        db = open_db()
        try:
            seed(db, [(37, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_38(self):
        db = open_db()
        try:
            seed(db, [(38, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

    def test_branch_39(self):
        db = open_db()
        try:
            seed(db, [(39, 4)], [])
            self.assertIn("stock", snapshot(db))
        finally:
            db.close()

