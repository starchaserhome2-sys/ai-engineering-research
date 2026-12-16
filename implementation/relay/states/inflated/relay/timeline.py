"""Reconstruct a branch report without leaking later observations."""


def project(rows, effective, known):
    latest = {}
    for event, tool, minute, received, state in rows:
        if minute > effective or received > known:
            continue
        rank = (minute, event)
        if tool not in latest or rank > latest[tool][0]:
            latest[tool] = (rank, state)
    return [[tool, latest[tool][1]] for tool in sorted(latest)]
