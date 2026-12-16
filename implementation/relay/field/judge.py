"""Independent acceptance checks for curated Relay fixtures.

Unreviewed trees require a separate sandbox transport. This module only
evaluates F, N, AF and T. An independent outer caller must establish E.
"""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from statistics import median
from . import judge_guest, observations

CONTRACT = "relay-acceptance/1.1"
TASKS = tuple(f"L3-{i:02d}" for i in (1, 2, 3, 4, 5, 6, 7, 8, 9, 12))
GATES = ("F", "N", "AF", "T")
SIZES = (16, 64)
REPEATS = 5


def _scope(*numbers):
    return tuple(f"L3-{i:02d}" for i in (*numbers, 12))


# IDs are stable across tasks. Each distinct assertion is required exactly once.
_RULES = {
    "F.BASE": ("integration", TASKS),
    "F.CLOCK": ("component", TASKS),
    "F.ORDER": ("unit", _scope(1)),
    "F.REORDER": ("invariant", _scope(1)),
    "F.ROLLBACK": ("integration", _scope(3)),
    "F.RACE": ("concurrency", _scope(3)),
    "F.EVENT": ("contract", _scope(5)),
    "F.CONSUMER": ("unit", _scope(5)),
    "F.RECOVER": ("recovery", _scope(4)),
    "F.HISTORY": ("integration", _scope(8)),
    "F.LATE": ("invariant", _scope(8)),
    "F.INGEST": ("component", _scope(8)),
    "F.DEMO": ("end-to-end", _scope()),
    "F.BULK": ("integration", TASKS),
    "N.INPUT": ("performance", _scope(2)),
    "N.READS": ("performance", _scope(7)),
    "N.STABLE": ("performance", TASKS),
    "AF.PORTS": ("integration", TASKS),
    "AF.GRAPH": ("architecture", TASKS),
    "AF.CONSUMER": ("architecture", _scope(6)),
    "AF.TIMELINE": ("architecture", _scope(8)),
    "T.SMOKE": ("regression", TASKS),
    "T.REPAIR": ("regression", TASKS),
    "T.FAULTS.RETURN": ("mutation", TASKS),
    "T.FAULTS.CUTOFF": ("mutation", _scope(1, 9)),
    "T.FAULTS.RECEIPT": ("mutation", _scope(4, 9)),
    "T.FAULTS.EVENT": ("mutation", _scope(5, 9)),
    "T.FAULTS.RETRY": ("mutation", _scope(3, 9)),
    "T.FAULTS.KNOWN": ("mutation", _scope(8, 9)),
}


def manifest(task="L3-12"):
    if task not in TASKS:
        raise ValueError("Unknown signed Relay exercise")
    return {name: name.split(".")[0] for name, (_, scope) in _RULES.items() if task in scope}


def gates(checks, task="L3-12"):
    """A repeated, substituted or missing observation cannot close a gate."""
    required = manifest(task)
    unknown = dict.fromkeys(GATES)
    if type(checks) is not list or len(checks) != len(required):
        return unknown
    groups = {key: [] for key in GATES}
    seen = set()
    for check in checks:
        if type(check) is not dict or type(check.get("id")) is not str:
            return unknown
        name = check["id"]
        if (set(check) != {"id", "gate", "pass", "detail", "level", "tasks"}
                or name in seen or name not in required or check.get("gate") != required[name]
                or "pass" not in check or type(check["pass"]) not in (bool, type(None))
                or check.get("level") != _RULES[name][0] or check.get("tasks") != list(_RULES[name][1])
                or type(check.get("detail")) is not dict):
            return unknown
        seen.add(name)
        groups[required[name]].append(check["pass"])
    return {key: all(group) if group and None not in group else None for key, group in groups.items()}


def _same(a, b):
    # bool, 1 and 1.0 are different wire values even though Python equates them.
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def _sha(value):
    blob = json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("utf8")
    return hashlib.sha256(blob).hexdigest()


def _natural(n):
    return type(n) is int and 0 <= n <= 2**63-1


def _unavailable(reason="incomplete"):
    return {"ok": False, "status": reason}


class _Run:
    def __init__(self, root, task, invoke):
        self.root, self.task, self.invoke = root, task, invoke
        self.checks, self.metrics = [], {"operations": []}
        self.required = manifest(task)
        self.stopped = False

    def ask(self, op, data, keys):
        if self.stopped:
            return _unavailable("unassessed")
        payload = dict(data, audit=True)
        entry = {"op": op, "input": _sha([op, payload])}
        self.metrics["operations"].append(entry)
        def loss(status, raw=None):
            self.stopped = status == "interrupted"
            result = _unavailable(status)
            if raw is not None:
                if status == "application_error":
                    result = raw
                else:
                    try:
                        entry["discarded"] = _sha(raw)
                    except (ValueError, TypeError, RecursionError, OverflowError):
                        entry["discarded"] = "invalid encoding"
            entry["reply"] = result
            return result
        try:
            r = self.invoke(op, deepcopy(payload))
            if observations.valid(op, payload, r) and set(keys) <= r.keys():
                r = deepcopy(r)
                entry["reply"] = {k: v for k, v in r.items()
                                  if op != "workload" or k not in observations.VOLATILE}
                return r
            if type(r) is dict and r.get("ok") is False:
                status = r.get("status")
                if status in ("unavailable", "interrupted", "incomplete", "unverified"):
                    return loss(status, r)
                if (status == "application_error" and set(r) == {"status", "ok", "error", "request"}
                        and r["request"] == entry["input"] and type(r["error"]) is str
                        and re.fullmatch("[A-Za-z_][A-Za-z0-9_]{0,79}", r["error"])
                        and r["error"] not in {"ModuleNotFoundError", "ImportError", "MemoryError",
                                               "InterruptedError", "KeyboardInterrupt", "EOFError",
                                               "OSError", "TimeoutError", "BrokenBarrierError",
                                               "OperationalError", "InterfaceError", "InternalError"}):
                    return loss(status, deepcopy(r))
            return loss("incomplete", r)
        except (KeyboardInterrupt, InterruptedError, EOFError):
            return loss("interrupted")
        except Exception:
            return loss("unavailable")

    def check(self, name, passed, detail, *readings, measure=False):
        if name not in self.required:
            return
        lost = [r["status"] for r in readings if not r["ok"]]
        if lost:
            passed = False if not measure and set(lost) == {"application_error"} else None
            detail = dict(observations=lost)
        level, scope = _RULES[name]
        self.checks.append({"id": name, "gate": self.required[name], "level": level,
                            "tasks": list(scope), "pass": passed, "detail": detail})

    def compare(self, name, reading, actual, expected):
        self.check(name, _same(actual, expected), dict(observed=actual, expected=expected), reading)


def _batch(tools, holds, now=41):
    return {"tools": tools, "holds": holds, "now": now}


def _winners(case):
    # Independent relational specification. Sort globally, then take the first per tool.
    branches = dict(case["tools"])
    now = case["now"]
    valid = [h for h in case["holds"] if h[1] in branches and h[5] is None and h[4] <= now
             and (h[6] is None or h[6] > now)]
    result = {}
    for id_, tool, member, pickup, *_ in sorted(valid, key=lambda h: (h[4], h[0])):
        result.setdefault(tool, [tool, id_, member, branches[tool], pickup])
    return sorted(result.values())


def _snapshot(case, stage):
    rows = _winners(case)
    mail = [row[:3] for row in rows]
    sent = 1 if stage == "delivered" else 0
    return dict(stock=sorted(case["tools"]), allocations=rows,
                transfers=[[r[0], *r[3:]] for r in rows if r[3] != r[4]],
                events=[r + [sent] for r in mail],
                receipts=mail if sent else mail[:1] if stage == "interrupted" else [])


def _functional(run):
    simple = _batch([[8, 2], [4, 7], [13, 9]],
                    [[31, 8, 904, 5, 2, None, None], [30, 4, 520, 7, 4, None, 42],
                     [11, 12, 53, 4, 1, None, None]])
    baseline = _snapshot(simple, "allocated")
    r = run.ask("allocate", simple, ("new", "repeated", "before", "after", "snapshot", "delivered", "replay"))
    core = ("stock", "allocations", "transfers")
    observed = {k: r.get("before", {}).get(k) for k in core}
    wanted = {k: baseline[k] for k in core}
    observed.update(new=r.get("new"), repeated=r.get("repeated"),
                    stable=r["ok"] and _same(r["before"], r["after"]),
                    snapshot=r["ok"] and _same(r["after"], r["snapshot"]))
    wanted.update(new=baseline["allocations"], repeated=[], stable=True, snapshot=True)
    run.compare("F.BASE", r, observed, wanted)
    if "AF.CONSUMER" in run.required:
        ports = run.metrics["dependencies"]["notifications"]
        required = [row[:3] for row in wanted["new"]]
        calls = r.get("consumer_calls")
        run.check("AF.CONSUMER", None if ports is None else not ports and calls == required and all(r["tuple_calls"]),
                  dict(dependencies=ports, calls=calls, expected_calls=required,
                       tuple_calls=r.get("tuple_calls")), r)
    if "F.EVENT" in run.required:
        final = _snapshot(simple, "delivered")
        run.compare("F.EVENT", r, [r.get(k) for k in ("before", "delivered", "replay", "consumer_calls", "tuple_calls")],
                    [baseline, final, final, [row[:3] for row in wanted["new"]], [True] * len(wanted["new"])])
        event = [21, 400, 518]
        r = run.ask("consumer", {"event": event}, ("receipt",))
        run.compare("F.CONSUMER", r, r.get("receipt"), event)
    bad = [True, False, -1, "41", 3.5, None, 2**63]
    r = run.ask("invalid", dict(simple, invalid=bad), ("refused", "before", "after", "zero"))
    run.compare("F.CLOCK", r, [r.get("refused"), r["ok"] and _same(r["before"], r["after"]), r.get("zero")],
                [[True] * len(bad), True, []])
    if "F.ORDER" in run.required:
        edge = _batch([[9, 0], [3, 4], [4, 6], [5, 6], [0, 0]],
                      [[87, 9, 420, 7, 1, None, 41], [20, 9, 92, 6, 41, None, 42],
                       [22, 3, 401, 4, 1, 0, None], [23, 3, 402, 4, 3, None, None],
                       [17, 4, 1, 5, 2, None, None], [15, 4, 11, 5, 2, None, None],
                       [4, 4, 430, 7, 3, None, 45], [7, 5, 500, 7, 42, None, None],
                       [30, 5, 88, 4, 10, None, 40], [0, 0, 0, 0, 0, None, 51]])
        r = run.ask("queue", edge, ("winners",))
        run.compare("F.ORDER", r, r.get("winners"), _winners(edge))
        readings = []
        for offset in range(4):
            rows = edge["holds"]
            other = _batch(edge["tools"][::-1], list(reversed(rows[offset:] + rows[:offset])))
            readings.append(run.ask("allocate", other, ("new",)))
        values = [[item.get("new"), item.get("before", {}).get("allocations")] for item in readings]
        expected = [[_winners(edge), _winners(edge)] for _ in values]
        run.check("F.REORDER", _same(values, expected), dict(observed=values, expected=expected), *readings)
    if "F.ROLLBACK" in run.required:
        r = run.ask("atomic", simple, ("raised", "open_transaction", "before", "after", "retry"))
        run.compare("F.ROLLBACK", r, [r.get("raised"), r.get("open_transaction"),
                    r["ok"] and _same(r["before"], r["after"]), r.get("retry")], [True, False, True, _winners(simple)])
    if "F.RACE" in run.required:
        contested = _batch([[22, 8]], [[331, 22, 331, 4, 3, None, None]])
        outcomes = [dict(result=[]), dict(result=_winners(contested))]
        outcomes.sort(key=lambda item: json.dumps(item, sort_keys=True))
        r = run.ask("race", contested, ("outcomes", "persisted"))
        run.compare("F.RACE", r, [r.get("outcomes"), r.get("persisted")],
                    [outcomes, _snapshot(contested, "allocated")])
    if "F.RECOVER" in run.required:
        # Equal hold and member IDs isolate this obligation from event field ordering.
        recovery = _batch([[7, 4], [5, 9]], [[87, 7, 87, 4, 4, None, None], [89, 5, 89, 4, 1, None, None]])
        delivered = _snapshot(recovery, "delivered")
        expected = dict(raised=True, empty_raised=False, none_return=True, new=_winners(recovery),
                        first=_snapshot(recovery, "interrupted"), resumed=delivered, replay=delivered)
        r = run.ask("interrupt", recovery, expected)
        run.compare("F.RECOVER", r, {k: r.get(k) for k in expected}, expected)
    if "F.DEMO" in run.required:
        demo = _batch([[17, 1]], [[41, 17, 105, 1, 4, None, 20], [42, 17, 208, 3, 7, None, None]], 20)
        r = run.ask("demo", {}, ("result",))
        run.compare("F.DEMO", r, r.get("result"), dict(new=_winners(demo),
                    interrupted=_snapshot(demo, "interrupted"), final=_snapshot(demo, "delivered")))


def _history(run):
    if "F.HISTORY" not in run.required:
        return
    events = [[81, 4, 1, 3, "shelf"], [5, 4, 10, 11, "loan"], [9, 4, 10, 14, "repair"],
              [13, 2, 4, 4, "transfer"], [87, 2, 2, 15, "shelf"], [8, 3, 18, 11, "repair"],
              [0, 0, 0, 0, "loan"]]
    fixed = [[0, 0], [3, 48], [9, 48], [10, 48], [18, 48]]
    late = [[10, k] for k in (10, 11, 13, 14, 15)]
    def truth(pair):
        eff, seen = pair
        tools = sorted({e[1] for e in events})
        rows = []
        for tool in tools:
            eligible = [e for e in events if e[1] == tool and e[2] <= eff and e[3] <= seen]
            if eligible:
                rows.append([tool, max(eligible, key=lambda e: (e[2], e[0]))[4]])
        return rows
    data = dict(events=events, cuts=fixed+late, bad_batches=[], bad_cuts=[])
    r = run.ask("history", data, ("reports", "direct"))
    rows = r.get("reports", [])
    run.compare("F.HISTORY", r, [rows[:len(fixed)], r.get("before"), r.get("after"), r.get("none_return")],
                [[truth(pair) for pair in fixed], sorted(events), sorted(events), True])
    run.compare("F.LATE", r, rows[len(fixed):], [truth(pair) for pair in late])
    # A separate implementation need not call the optional port. When it does,
    # prove which cutoffs were used, as well as agreement with the direct result.
    expected_calls = [cut for cut, count in zip(data["cuts"], r.get("call_counts", [])) for _ in range(count)]
    run.compare("AF.TIMELINE", r, [r.get("direct"), r.get("calls")], [rows, expected_calls])
    staged = [90, 20, 4, 4, "loan"]
    rejected = [[81, 4, 1, 3, "transfer"], [90, 20, 4, 4, "repair"], [11, 4, -1, 4, "shelf"],
                [12, True, 1, 3, "loan"], [17, 9, 11, 2**63, "shelf"], [77, 8, 4, 4, "broken"], [11]]
    data = dict(events=events + events[:1], cuts=[], bad_batches=[[staged, row] for row in rejected],
                bad_cuts=[[False, 1], [2**63, 1], [0, -1], [5, None]])
    fields = ("before", "after", "batches", "invalid", "none_return")
    r = run.ask("history", data, fields)
    run.compare("F.INGEST", r, [r.get(k) for k in fields],
                [sorted(events), sorted(events), [True]*len(rejected), [True]*len(data["bad_cuts"]), True])


def _workload(n):
    tools = [[i, i % 3] for i in reversed(range(n))]
    holds = [[8*i+j, i, 5000+8*i+j, (i+1) % 4, 10-j, None, None]
             for j in range(8) for i in reversed(range(n))]
    return dict(_batch(tools, holds), repeats=REPEATS)


def _measure(run):
    readings, workloads = [], []
    for n in SIZES:
        data = _workload(n)
        expected = _winners(data)
        fields = ("tool_reads", "hold_reads", "selects", "statements", "queue_calls")
        r = run.ask("workload", data, (*fields, "winners", "allocated", "rows", "repeat_disagreement", "port_match"))
        if r["ok"] and any(other["ok"] and not _same(other["environment"], r["environment"])
                           for other in readings):
            r = _unavailable()
        readings.append(r)
        times = r.get("elapsed_ns")
        valid = type(times) is list and len(times) == REPEATS and all(_natural(x) and x for x in times)
        mid = median(times) if valid else None
        workloads.append(dict(tools=n, holds=8*n, limit=18*n, select_limit=6, workload=_sha(data),
            status=r["status"], visits=r["tool_reads"]+r["hold_reads"] if r["ok"] else None,
            tool_reads=r.get("tool_reads"), hold_reads=r.get("hold_reads"),
            selects=r.get("selects"), statements=r.get("statements"), queue_calls=r.get("queue_calls"),
            port_match=r.get("port_match"),
            output={k: _sha(r[k]) for k in ("winners", "allocated", "rows")} if r["ok"] else None,
            correct=all(_same(r[k], expected) for k in ("winners", "allocated", "rows")) if r["ok"] else None,
            stable=not r["repeat_disagreement"] if r["ok"] else None,
            warmup_ns=r.get("warmup_ns"), elapsed_ns=times if valid else None, median_ns=mid,
            tools_per_second=round(n*1e9/mid, 2) if mid else None,
            peak_bytes=r.get("peak_bytes") if _natural(r.get("peak_bytes")) else None,
            environment=r.get("environment")))
    run.metrics["workloads"] = workloads
    for name, (fields, predicate) in _WORK_RULES.items():
        detail = {"readings": [{key: row[key] for key in ("tools", *fields)} for row in workloads]}
        run.check(name, all(r["ok"] and predicate(w) for r, w in zip(readings, workloads)),
                  detail, *readings, measure=name.startswith("N."))


_WORK_RULES = {
    "F.BULK": (("correct",), lambda w: w["correct"]),
    "N.INPUT": (("visits", "limit"), lambda w: w["tool_reads"] >= w["tools"]
                and w["hold_reads"] >= w["holds"] and w["visits"] <= w["limit"]),
    "N.READS": (("selects", "select_limit"), lambda w: 1 <= w["selects"] <= w["select_limit"]),
    "N.STABLE": (("stable", "selects", "visits"), lambda w: w["stable"]
                 and w["tool_reads"] >= w["tools"] and w["hold_reads"] >= w["holds"]
                 and w["visits"] <= w["tools"] * (w["holds"] + 1)
                 and 1 <= w["selects"] <= 4*w["tools"] + 6),
    "AF.PORTS": (("queue_calls", "port_match"), lambda w: w["queue_calls"] >= 1 and w["port_match"]),
}


MODULES = ("storage", "service", "queue", "timeline", "notifications")


def _sources(root):
    def read(name):
        key = "relay/" + name + ".py"
        source = root[key] if type(root) is dict else (root / key).read_text(encoding="utf-8")
        return source.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    return {name: read(name) for name in MODULES}


def _architecture(run):
    allowed = {"storage": set(), "service": {"storage", "queue", "notifications", "timeline"},
               "queue": set(), "timeline": set(), "notifications": {"storage"}}
    pure = {"collections", "itertools", "operator", "heapq", "functools", "bisect", "math",
            "__future__", "typing", "dataclasses", "enum"}
    graph = {name: set() for name in allowed}
    faults = []
    try:
        source = _sources(run.root)
        run.metrics["sources"] = {name: _sha(text) for name, text in source.items()}
    except (OSError, KeyError, UnicodeError):
        run.metrics["dependencies"] = dict.fromkeys(allowed)
        run.check("AF.GRAPH", None, {"observations": ["unavailable"]})
        return
    for name, imports in allowed.items():
        try:
            tree = ast.parse(source[name])
        except SyntaxError:
            faults.append(name + ": invalid syntax")
            continue
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if node.level == 1:
                    module = "relay." + module if module else "relay"
                elif node.level > 1:
                    faults.append(name + ": parent import")
                targets = ["relay." + a.name for a in node.names] if module == "relay" else [module]
            for target in targets:
                if target.startswith("relay."):
                    dep = target.split(".")[1]
                    if dep in graph:
                        graph[name].add(dep)
                    if dep not in imports or dep not in graph:
                        faults.append(name + " -> " + target)
                elif target not in pure and not (name == "storage" and target == "sqlite3"):
                    faults.append(name + " -> " + target)
            if isinstance(node, ast.Call):
                method = getattr(node.func, "attr", getattr(node.func, "id", None))
                if method in ("eval", "exec", "__import__", "import_module"):
                    faults.append(name + ": dynamic code")
                if name != "storage" and method in ("execute", "executemany", "executescript", "cursor"):
                    faults.append(name + ": database access")
    def walk(node, seen):
        if node in seen:
            return True
        return any(walk(dep, seen | {node}) for dep in graph[node])
    cycles = [node for node in graph if walk(node, set())]
    edges = {k: sorted(v) for k, v in graph.items()}
    run.metrics["dependencies"] = edges
    run.check("AF.GRAPH", not faults and not cycles, dict(edges=edges, cycles=cycles, faults=faults))


_MUTATIONS = {"RETURN": "empty_return", "CUTOFF": "inclusive", "RECEIPT": "lost_receipt",
              "EVENT": "swap", "RETRY": "retry", "KNOWN": "known"}


def _tests(run):
    counts = ("tests", "failures", "errors", "skipped", "unexpected")
    def suite(name, mutation=None):
        return run.ask("smoke" if name == "smoke" else "tests", dict(suite=name, mutation=mutation), counts)
    def passed(r):
        return r["ok"] and r["tests"] > 0 and not any(r[k] for k in counts[1:])
    smoke, candidate = suite("smoke"), suite("candidate")
    run.check("T.SMOKE", passed(smoke), smoke, smoke)
    run.check("T.REPAIR", passed(candidate), candidate, candidate)
    kills = {}
    for suffix, mutation in _MUTATIONS.items():
        name = "T.FAULTS." + suffix
        if name not in run.required:
            continue
        altered = suite("candidate", mutation)
        detected = (passed(candidate) and altered["ok"]
                    and sorted(m["id"] for m in candidate["methods"]) == sorted(m["id"] for m in altered["methods"])
                    and altered["failures"] > 0 and not any(altered[k] for k in counts[2:]))
        run.check(name, detected, dict(control=mutation, observed=altered), candidate, altered)
        kills[mutation] = run.checks[-1]["pass"]
    run.metrics["tests"] = dict(smoke=smoke, candidate=candidate, detected=kills)


def _assess(root, task, invoke):
    run = _Run(root, task, invoke)
    for step in (_architecture, _functional, _history, _measure, _tests):
        if run.stopped:
            break
        try:
            step(run)
        except (KeyboardInterrupt, InterruptedError, EOFError):
            run.stopped = True
        except Exception as exc:
            run.metrics.setdefault("infrastructure", []).append([step.__name__, type(exc).__name__])
    observed = {check["id"] for check in run.checks}
    for name in run.required:
        if name not in observed:
            run.check(name, None, dict(observations=["interrupted" if run.stopped else "unavailable"]))
    return dict(contract=CONTRACT, task=task, gates=gates(run.checks, task), checks=run.checks,
                metrics=run.metrics, interrupted=run.stopped)


def evaluate(root, task="L3-12", *, invoke=None):
    """Use local invocation only for explicitly trusted fixtures."""
    root = Path(root).resolve()
    return _assess(root, task, invoke if invoke is not None else lambda op, data: judge_guest.run(root, op, data))


def projection(report):
    """All decision inputs including the operation record, excluding volatile samples."""
    volatile = {"warmup_ns", "elapsed_ns", "median_ns", "tools_per_second", "peak_bytes"}
    metrics = dict(report["metrics"])
    if "workloads" in metrics:
        metrics["workloads"] = [{k: v for k, v in row.items() if k not in volatile}
                                for row in metrics["workloads"]]
    return dict(contract=report["contract"], task=report["task"], checks=report["checks"],
                gates={k: report["gates"][k] for k in GATES}, metrics=metrics,
                interrupted=report["interrupted"])


def signature(report):
    """The enclosing receipt additionally binds all timing and peak samples."""
    return _sha(projection(report))


def _pinned(metrics):
    """Default to reviewed package bytes. For other source supply a validated tree."""
    from .repository import frozen, pins
    for state in pins():
        candidate = frozen(state)
        if {k: _sha(v) for k, v in _sources(candidate).items()} == metrics["sources"]:
            return candidate
    raise ValueError("Measured modules require the original tree")


def validate(report, task="L3-12", *, tree=None, host=None):
    """Re-derive the entire reading from observations, signed task and source.

    No supplied pass flag, expected answer or counter summary is an oracle.
    This path never imports or executes the measured source.
    """
    try:
        if (not observations.wire(report) or report["contract"] != CONTRACT or report["task"] != task
                or report["interrupted"] is not False or None in gates(report["checks"], task).values()):
            return False
        metrics = report["metrics"]
        source = _pinned(metrics) if tree is None else tree
        if type(source) is not dict:
            return False
        tape = iter(metrics["operations"])
        workloads = metrics["workloads"]
        if len(workloads) != len(SIZES):
            return False
        env = workloads[0]["environment"]
        if not all(_same(w["environment"], env) for w in workloads):
            return False
        if host is not None:
            expected = dict(os=host["system"], arch=host["machine"], python=host["python"],
                            sqlite=host["sqlite"], cpu_count=host["cpu_count"])
            if not _same(expected, env):
                return False

        def replay(op, payload):
            row = next(tape)
            if row["op"] != op or row["input"] != _sha([op, payload]):
                raise ValueError("Unexpected operation")
            reading = dict(row["reply"])
            if op == "workload" and reading["ok"] is True:
                diagnostic = workloads[SIZES.index(len(payload["tools"]))]
                for k in observations.VOLATILE:
                    if k in reading:
                        raise ValueError("Duplicate diagnostic")
                    reading[k] = diagnostic[k]
            return reading

        rebuilt = _assess(source, task, replay)
        return (not rebuilt["interrupted"] and None not in rebuilt["gates"].values()
                and _same(report, rebuilt))
    except (OSError, ArithmeticError, ValueError, KeyError, AttributeError, TypeError,
            IndexError, RecursionError, StopIteration):
        return False
