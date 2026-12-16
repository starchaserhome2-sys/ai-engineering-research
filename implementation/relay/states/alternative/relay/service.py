"""Circulation entry points."""
from . import notifications, queue, storage, timeline


class Interrupted(RuntimeError):
    """The delivery worker stopped after committing a receipt."""


def allocate(db, now):
    if type(now) is not int or not 0 <= now < 2**63:
        raise ValueError("Invalid minute")
    with storage.transaction(db):
        tools, holds = storage.load(db)
        assignments = queue.choose(tools, holds, now)
        for row in assignments:
            storage.reserve(db, row)
            storage.publish(db, row[:3])
    return assignments


def deliver(db, *, interrupt=False):
    for event in storage.pending(db):
        receipt = notifications.consume(event)
        with storage.transaction(db):
            storage.record(db, receipt)
        if interrupt:
            raise Interrupted("Receipt durable, event still pending")
        with storage.transaction(db):
            storage.acknowledge(db, event[0])


def ingest(db, observations):
    """Load the reporting feed without changing the operational stock."""
    if not isinstance(observations, (list, tuple)):
        raise ValueError("Expected a batch of observations")
    with storage.transaction(db):
        for row in observations:
            if not isinstance(row, (list, tuple)) or len(row) != 5:
                raise ValueError("Invalid observation shape")
            if any(type(n) is not int or not 0 <= n < 2**63 for n in row[:4]):
                raise ValueError("Invalid observation number")
            if type(row[4]) is not str or row[4] not in ("shelf", "loan", "transfer", "repair"):
                raise ValueError("Invalid equipment state")
            storage.observe(db, tuple(row))


def history(db, effective, known):
    """Report the state effective by one minute and known by another."""
    if any(type(n) is not int or not 0 <= n < 2**63 for n in (effective, known)):
        raise ValueError("Invalid reporting minute")
    return timeline.project(storage.observations(db), effective, known)
