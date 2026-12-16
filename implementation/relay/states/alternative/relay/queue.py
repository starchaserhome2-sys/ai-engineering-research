"""Arrange active requests into branch-independent queues before assignment."""


def choose(tools, holds, now):
    by_tool = {}
    for hold, tool, member, pickup, joined, cancelled, expires in holds:
        active = cancelled is None and joined <= now and (expires is None or expires > now)
        if active:
            by_tool.setdefault(tool, []).append((joined, hold, member, pickup))

    assignments = []
    for tool, source in tools:
        if tool in by_tool:
            _, hold, member, target = min(by_tool[tool])
            assignments.append([tool, hold, member, source, target])
    assignments.sort()
    return assignments
