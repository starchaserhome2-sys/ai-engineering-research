"""One current winner for each tool. The queue never performs I/O."""


def eligible(row, now):
    _, _, _, _, joined, cancelled, expires = row
    return joined <= now and cancelled is None and (expires is None or now < expires)


def choose(tools, holds, now):
    origins = dict(tools)
    winners = {}
    for row in holds:
        hold, tool, _, _, joined, _, _ = row
        if tool not in origins or not eligible(row, now):
            continue
        current = winners.get(tool)
        if current is None or (joined, hold) < (current[4], current[0]):
            winners[tool] = row
    return [
        [tool, row[0], row[2], origins[tool], row[3]]
        for tool, row in sorted(winners.items())
    ]
