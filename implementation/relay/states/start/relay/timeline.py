"""Reporting projection for the branch dashboard."""


def project(rows, effective, known):
    latest = {}
    for event, tool, minute, received, state in rows:
        if minute <= effective and (tool not in latest or event > latest[tool][0]):
            latest[tool] = (event, state)
    return [[tool, latest[tool][1]] for tool in sorted(latest)]
