"""Run one returned drill through the desk and two delivery attempts."""
import argparse
import json

from . import Interrupted, allocate, deliver, open_db, seed, snapshot


def demo():
    db = open_db()
    try:
        seed(db, [(17, 1)], [
            (41, 17, 105, 1, 4, None, 20),
            (42, 17, 208, 3, 7, None, None),
        ])
        new = allocate(db, 20)
        try:
            deliver(db, interrupt=True)
        except Interrupted:
            pass
        interrupted = snapshot(db)
        deliver(db)
        return dict(new=new, interrupted=interrupted, final=snapshot(db))
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="relay")
    parser.add_argument("operation", choices=("demo",))
    parser.parse_args()
    print(json.dumps(demo(), sort_keys=True))
