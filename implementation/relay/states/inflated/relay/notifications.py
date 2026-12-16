"""The existing pickup display consumes a version-one allocation event."""


def consume(event):
    tool, hold, member = event
    return [tool, hold, member]
