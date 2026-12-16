"""SQLite tables used by circulation and the local delivery worker."""
import sqlite3


_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock(
    tool_id INTEGER PRIMARY KEY, branch_id INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS holds(
    hold_id INTEGER PRIMARY KEY, tool_id INTEGER NOT NULL, member_id INTEGER NOT NULL,
    pickup_branch INTEGER NOT NULL, joined INTEGER NOT NULL, cancelled INTEGER, expires INTEGER
);
CREATE INDEX IF NOT EXISTS holds_by_tool ON holds(tool_id, joined, hold_id);
CREATE TABLE IF NOT EXISTS observations(
    event_id INTEGER PRIMARY KEY, tool_id INTEGER NOT NULL, effective INTEGER NOT NULL,
    received INTEGER NOT NULL, state TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS allocations(
    tool_id INTEGER PRIMARY KEY REFERENCES stock, hold_id INTEGER NOT NULL UNIQUE REFERENCES holds,
    member_id INTEGER NOT NULL, from_branch INTEGER NOT NULL, to_branch INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS transfers(
    tool_id INTEGER PRIMARY KEY REFERENCES allocations,
    from_branch INTEGER NOT NULL, to_branch INTEGER NOT NULL,
    CHECK (from_branch <> to_branch)
);
CREATE TABLE IF NOT EXISTS events(
    tool_id INTEGER PRIMARY KEY REFERENCES allocations, hold_id INTEGER NOT NULL,
    member_id INTEGER NOT NULL, sent INTEGER NOT NULL DEFAULT 0 CHECK (sent IN (0,1))
);
CREATE TABLE IF NOT EXISTS receipts(
    tool_id INTEGER PRIMARY KEY REFERENCES events, hold_id INTEGER NOT NULL, member_id INTEGER NOT NULL
);
"""


def open_db(path=":memory:"):
    """Create or reconnect to one desk's persistent stock and pickup queue."""
    db = sqlite3.connect(path, isolation_level=None, timeout=5)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(_SCHEMA)
        return db
    except sqlite3.Error:
        db.close()
        raise


def transaction(db):
    """Take the writer reservation. Connection context exit commits or rolls back."""
    db.execute("BEGIN IMMEDIATE")
    return db


def _validate(rows, width, optional=()):
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != width:
            raise ValueError("Incorrect row shape")
        for index, value in enumerate(row):
            if index in optional and value is None:
                continue
            if type(value) is not int or not 0 <= value < 2**63:
                raise ValueError("Expected nonnegative SQLite integers")


def seed(db, tools, holds):
    """Load a batch atomically. Reservations can refer to tools still on loan."""
    tools, holds = list(tools), list(holds)
    _validate(tools, 2)
    _validate(holds, 7, (5, 6))
    with transaction(db):
        db.executemany("INSERT INTO stock VALUES (?,?)", tools)
        db.executemany("INSERT INTO holds VALUES (?,?,?,?,?,?,?)", holds)


def snapshot(db):
    """Read the public projections in a stable order."""
    return {
        name: [list(row) for row in db.execute(f"SELECT * FROM {name} ORDER BY tool_id")]
        for name in ("stock", "allocations", "transfers", "events", "receipts")
    }


def load(db):
    rows = db.execute("""
        SELECT s.tool_id, s.branch_id, h.*
        FROM stock AS s
        LEFT JOIN holds AS h ON h.tool_id = s.tool_id
        WHERE NOT EXISTS (SELECT 1 FROM allocations AS a WHERE a.tool_id = s.tool_id)
    """)
    tools = {}
    holds = []
    for tool, source, *request in rows:
        tools[tool] = source
        if request[0] is not None:
            holds.append(tuple(request))
    return list(tools.items()), holds


def reserve(db, assignment):
    tool, hold, member, source, target = assignment
    db.execute("INSERT INTO allocations VALUES (?,?,?,?,?)", assignment)
    if source != target:
        db.execute("INSERT INTO transfers VALUES (?,?,?)", (tool, source, target))


def publish(db, event):
    db.execute("INSERT INTO events(tool_id,hold_id,member_id) VALUES (?,?,?)", event)


def pending(db):
    return db.execute(
        "SELECT tool_id,hold_id,member_id FROM events WHERE sent=0 ORDER BY tool_id"
    ).fetchall()


def acknowledge(db, tool):
    db.execute("UPDATE events SET sent=1 WHERE tool_id=?", (tool,))


def record(db, receipt):
    db.execute(
        "INSERT INTO receipts(tool_id,hold_id,member_id) "
        "SELECT ?,?,? WHERE NOT EXISTS (SELECT 1 FROM receipts WHERE tool_id=?)",
        (*receipt, receipt[0])
    )


def observations(db):
    return db.execute("SELECT * FROM observations").fetchall()


def observe(db, row):
    try:
        db.execute("INSERT INTO observations VALUES (?,?,?,?,?)", row)
    except sqlite3.IntegrityError as exc:
        previous = db.execute(
            "SELECT * FROM observations WHERE event_id=?", (row[0],)
        ).fetchone()
        if previous is None:
            raise
        if previous != row:
            raise ValueError("Conflicting observation ID") from exc
