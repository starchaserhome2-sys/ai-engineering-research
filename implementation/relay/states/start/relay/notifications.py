"""Projection used by the pickup desk."""
from . import storage


def consume(event):
    tool, member, hold = event
    return [tool, hold, member]


def prepare(db, event):
    receipt = consume(event)
    receipt[2] = storage.contact(db, event[0])
    return receipt
