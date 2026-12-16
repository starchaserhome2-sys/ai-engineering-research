"""Replay the visible observations in business time, breaking ties by ID."""


def project(rows, effective, known):
    visible = (row for row in rows if row[2] <= effective and row[3] <= known)
    current = {}
    for _, tool, _, _, state in sorted(visible, key=lambda row: (row[2], row[0])):
        current[tool] = state
    return [[tool, current[tool]] for tool in sorted(current)]
