"""Relay 1.1 measurement admission. A returned value must precede a verdict."""
import hashlib
import json
import math
import re

PROJECTIONS = dict(stock=2, allocations=5, transfers=3, events=4, receipts=3)
STATES = ("loan", "repair", "shelf", "transfer")
COUNTS = ("tests", "failures", "errors", "skipped", "unexpected", "subtests")
VOLATILE = ("elapsed_ns", "warmup_ns", "peak_bytes")


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def wire(v):
    """Require JSON-native types even for callbacks without a serialisation step."""
    if type(v) is dict:
        return all(type(k) is str and wire(x) for k, x in v.items())
    if type(v) is list:
        return all(wire(x) for x in v)
    return type(v) in (str, int, bool, type(None)) or type(v) is float and math.isfinite(v)


def natural(x):
    return type(x) is int and 0 <= x < 2**63


def _keys(obj, names):
    return type(obj) is dict and obj.keys() == set(names)


def _array(row, width):
    return type(row) is list and len(row) == width


def _row(row, width):
    return _array(row, width) and all(map(natural, row))


def _rows(rows, width):
    return type(rows) is list and all(_row(row, width) for row in rows)


def _flags(row, width):
    return _array(row, width) and all(type(x) is bool for x in row)


def snapshot(s):
    """Domains of a single table reading. Business agreement is judged separately."""
    return (_keys(s, PROJECTIONS) and all(_rows(s[k], n) for k, n in PROJECTIONS.items())
            and all(row[-1] in (0, 1) for row in s["events"]))


def _database(s):
    # The protected SELECT reads one primary-key row per tool, in ascending order.
    return snapshot(s) and all([row[0] for row in rows] == sorted({row[0] for row in rows})
                               for rows in s.values())


def _seeded(s, data):
    return _database(s) and s["stock"] == sorted(data["tools"]) and all(
        not s[k] for k in PROJECTIONS if k != "stock")


def _history(p, r):
    def table(rows):
        return (type(rows) is list and all(_array(x, 5) and _row(x[:4], 4) and x[4] in STATES for x in rows)
                and [x[0] for x in rows] == sorted({x[0] for x in rows}))
    def reports(series):
        return _array(series, len(p["cuts"])) and all(type(rows) is list and all(
            _array(x, 2) and natural(x[0]) and x[1] in STATES for x in rows) for rows in series)
    return (table(r["before"]) and table(r["after"]) and reports(r["reports"]) and reports(r["direct"])
            and _rows(r["calls"], 2) and type(r["none_return"]) is bool
            and _row(r["call_counts"], len(p["cuts"])) and sum(r["call_counts"]) == len(r["calls"])
            and _flags(r["batches"], len(p["bad_batches"])) and _flags(r["invalid"], len(p["bad_cuts"])))


def _suite(p, r):
    if (not all(natural(r[k]) for k in COUNTS) or type(r["missing"]) is not bool
            or r["missing"] and any(r[k] for k in COUNTS)
            or not r["tests"] and any(r[k] for k in COUNTS)
            or r["failures"] + r["skipped"] + r["unexpected"] > r["tests"] + r["subtests"]):
        return False
    if p.get("audit") is not True:
        return True
    entries = r["methods"]
    if not _array(entries, r["tests"]):
        return False
    for row in entries:
        if (not _keys(row, ("id", *COUNTS[1:])) or type(row["id"]) is not str
                or not re.fullmatch("[a-f0-9]{64}", row["id"])
                or not all(natural(row[k]) for k in COUNTS[1:])
                or row["failures"] + row["skipped"] + row["unexpected"] > 1 + row["subtests"]):
            return False
    return all(r[k] == sum(m[k] for m in entries) for k in COUNTS[1:])


def _workload(data, r):
    env = r["environment"]
    if (not _keys(env, ("os", "arch", "python", "sqlite", "cpu_count"))
            or not all(type(env[k]) is str and 0 < len(env[k]) <= 100 and env[k].isprintable()
                       for k in ("os", "arch", "python", "sqlite"))
            or env["cpu_count"] is not None and not (natural(env["cpu_count"]) and env["cpu_count"])
            or not all(natural(r[k]) for k in ("tool_reads", "hold_reads", "selects", "statements", "queue_calls"))
            or not _flags(r["read_trace"], r["statements"]) or r["selects"] != sum(r["read_trace"])
            or not _array(r["calls"], r["queue_calls"]) or type(r["port_match"]) is not bool
            or type(r["repeat_disagreement"]) is not bool
            or not all(_rows(r[k], 5) for k in ("winners", "allocated", "rows"))
            or not _array(r["repetitions"], data["repeats"] + 1)):
        return False
    for call in r["calls"]:
        if (not _keys(call, ("tools", "holds", "now", "chosen")) or not natural(call["now"])
                or not _rows(call["tools"], 2) or not _rows(call["chosen"], 5)
                or type(call["holds"]) is not list or not all(
                    _array(row, 7) and _row(row[:5], 5) and all(v is None or natural(v) for v in row[5:])
                    for row in call["holds"])):
            return False
    expected = dict(tools=sorted(data["tools"]), holds=sorted(data["holds"]),
                    now=data["now"], chosen=r["allocated"])
    if r["port_match"] is not (bool(r["calls"]) and all(c == expected for c in r["calls"])):
        return False
    samples = r["repetitions"]
    if not all(_keys(sample, ("allocated", "rows")) and _rows(sample["allocated"], 5)
               and _rows(sample["rows"], 5) for sample in samples):
        return False
    changed = any(x["allocated"] != r["allocated"] or x["rows"] != r["rows"] for x in samples)
    return (r["repeat_disagreement"] is changed and _array(r["elapsed_ns"], data["repeats"])
            and all(natural(x) and x > 0 for x in [r["warmup_ns"], *r["elapsed_ns"]])
            and (r["peak_bytes"] is None or natural(r["peak_bytes"])))


_FIELDS = {
    "allocate": "new repeated before after snapshot delivered replay consumer_calls tuple_calls",
    "consumer": "receipt",
    "atomic": "raised open_transaction before after retry",
    "invalid": "before after refused zero",
    "queue": "tool_reads hold_reads winners",
    "interrupt": "raised empty_raised none_return new first resumed replay",
    "race": "outcomes persisted",
    "demo": "result",
    "history": "before after batches invalid calls call_counts reports direct none_return",
    "workload": ("tool_reads hold_reads winners allocated rows selects statements read_trace queue_calls "
                 "port_match calls repetitions repeat_disagreement environment warmup_ns elapsed_ns peak_bytes"),
    "smoke": "tests failures errors skipped unexpected missing subtests",
    "tests": "tests failures errors skipped unexpected missing subtests",
}


def _returned(op, p, r):
    if op == "allocate":
        return (all(_database(r[k]) for k in ("before", "after", "delivered", "replay"))
                and snapshot(r["snapshot"]) and _rows(r["new"], 5) and _rows(r["repeated"], 5)
                and _rows(r["consumer_calls"], 3) and _flags(r["tuple_calls"], len(r["consumer_calls"])))
    if op == "consumer":
        return _row(r["receipt"], 3)
    if op == "atomic":
        return (_seeded(r["before"], p) and _database(r["after"]) and _rows(r["retry"], 5)
                and type(r["raised"]) is bool and type(r["open_transaction"]) is bool)
    if op == "invalid":
        return (_seeded(r["before"], p) and _database(r["after"]) and _rows(r["zero"], 5)
                and _flags(r["refused"], len(p["invalid"])))
    if op == "queue":
        return _rows(r["winners"], 5) and natural(r["tool_reads"]) and natural(r["hold_reads"])
    if op == "interrupt":
        return (all(_database(r[k]) for k in ("first", "resumed", "replay")) and _rows(r["new"], 5)
                and all(type(r[k]) is bool for k in ("raised", "empty_raised", "none_return")))
    if op == "race":
        return (_database(r["persisted"]) and _array(r["outcomes"], 2) and all(
            item == {"error": "IntegrityError"} or _keys(item, ["result"]) and _rows(item["result"], 5)
            for item in r["outcomes"]))
    if op == "demo":
        d = r["result"]
        return (_keys(d, ["new", "interrupted", "final"]) and _rows(d["new"], 5)
                and snapshot(d["interrupted"]) and snapshot(d["final"]))
    if op == "history":
        return _history(p, r)
    if op == "workload":
        return _workload(p, r)
    return op in ("tests", "smoke") and _suite(p, r)


def valid(op, payload, reply):
    """Validate a returned operation against a judge-issued request, before comparison."""
    try:
        fields = ["ok", "status", *_FIELDS[op].split()]
        if payload.get("audit") is True:
            fields.append("request")
            if reply["request"] != digest([op, payload]):
                return False
            if op in ("tests", "smoke"):
                fields.append("methods")
        return (_keys(reply, fields) and reply["ok"] is True and reply["status"] == "returned"
                and wire(reply) and _returned(op, payload, reply))
    except (TypeError, AttributeError, KeyError, IndexError, ValueError, OverflowError, RecursionError):
        return False
