"""Select reservations for the returned stock."""


def choose(tools, holds, now):
    assignments = []
    for tool, branch in tools:
        matches = []
        for row in holds:
            hold, wanted, member, pickup, joined, cancelled, expires = row
            if wanted != tool or joined > now or cancelled:
                continue
            if expires is not None and expires < now:
                continue
            matches.append(row)
        if matches:
            winner = min(matches, key=lambda r: (r[4], -r[0]))
            assignments.append([tool, winner[0], winner[2], branch, winner[3]])
    return sorted(assignments)
