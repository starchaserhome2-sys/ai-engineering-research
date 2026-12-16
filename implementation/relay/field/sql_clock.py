"""Offline SQL clock diagnostic. Only the fixed synthetic query is permitted here."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import queue
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time

VERSION = "sql-clock/1.0"
SOURCE = Path(__file__).resolve().parents[1] / "foundations/benchline/benchline/worker.py"
PIN = "39ceabbc84af376c15d5b4d3be5a8457feba5d57751fbc970c9a0d6d02b9c275"
READY = b"SQL-CLOCK/1 READY\n"
STARTUP = 12.0
EXECUTION = 5.0
DELAY = 5.25
TASK = "late"
SQL = ("SELECT loan_id FROM loans CROSS JOIN clock "
       "WHERE returned IS NULL AND due < now ORDER BY loan_id")
FIXTURES = [{"loans":[[7,5,None],[3,15,None],[5,8,10]], "clock":[[10]]}]


def _worker():
    data = SOURCE.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError("Unverified worker")
    spec = importlib.util.spec_from_file_location("frozen_worker", SOURCE)
    worker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(worker)
    return worker


def _request(worker):
    if worker._check(TASK, SQL, FIXTURES, 1) is not None:
        raise ValueError("Invalid control")
    request = worker._json([TASK, SQL, FIXTURES, 1])
    if len(request) > worker.WIRE_BYTES:
        raise ValueError("Invalid payload")
    return request


def _child(delay):
    if (not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode
            or {key.upper() for key in os.environ} - {"SYSTEMROOT", "LC_CTYPE"}):
        return 1
    worker = _worker()
    if delay == "before":
        time.sleep(DELAY)
    sys.stdout.buffer.write(READY)
    sys.stdout.buffer.flush()
    request = sys.stdin.buffer.read(worker.WIRE_BYTES + 1)
    if request != _request(worker):
        return 1
    if delay == "after":
        time.sleep(DELAY)
    # Forward the original bytes to the unchanged worker, which validates them again.
    sys.stdin = io.TextIOWrapper(io.BytesIO(request), encoding="utf-8")
    return worker._child()


def _classify(worker, rows):
    if type(rows) is not list or len(rows) != 1 or not worker._valid_result(rows[0], 1):
        return dict(status="unverified evidence", reason="malformed result")
    row = rows[0]
    if row["error"] in worker.INFRA_ERRORS:
        return dict(status="evaluation unavailable", reason=row["error"])
    passed = row["ok"] and row["columns"] == ["loan_id"] and row["rows"] == [[7]]
    return dict(status="verified success" if passed else "verified failure",
                reason=row["error"], observed=row["rows"], steps=row["steps"],
                query_samples_ns=row["samples_ns"])


def _original(worker, delay):
    if delay == "before":
        # One controlled substitution in this private import. The parent deadline,
        # historical child bytes, command flags and request are unchanged.
        class DelayedLaunch:
            PIPE = subprocess.PIPE
            DEVNULL = subprocess.DEVNULL
            TimeoutExpired = subprocess.TimeoutExpired

            @staticmethod
            def run(argv, **kwargs):
                start = ("import runpy,sys,time; time.sleep(" + str(DELAY) +
                         "); runpy.run_path(sys.argv[1],run_name='__main__')")
                return subprocess.run([*argv[:-1], "-c", start, argv[-1]], **kwargs)
        worker.subprocess = DelayedLaunch
    return _classify(worker, worker.execute(TASK, SQL, FIXTURES, timeout=EXECUTION))


def _read_ready(stream, mailbox):
    try:
        token = stream.read(len(READY))
    except (ValueError, OSError):
        token = b""
    mailbox.put(token)


def _timeout(phase):
    return dict(status="evaluation unavailable", reason="timeout", timeout_phase=phase)


def _split(worker, delay, timings, startup, execution):
    # The startup allowance cannot buy extra time for an execution request.
    initial = time.monotonic()
    command = [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(Path(__file__).resolve()),
               "--child", delay]
    env = {"SystemRoot":os.environ["SystemRoot"]} if os.name == "nt" else {}
    with tempfile.TemporaryDirectory(prefix="benchline-clock-") as empty:
        with subprocess.Popen(command, cwd=empty, env=env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              close_fds=True, shell=False) as proc:
            mailbox = queue.Queue()
            reader = threading.Thread(target=_read_ready, args=(proc.stdout, mailbox), daemon=True)
            reader.start()
            try:
                try:
                    token = mailbox.get(timeout=max(0, startup - (time.monotonic() - initial)))
                except queue.Empty:
                    return _timeout("startup")
                if time.monotonic() - initial >= startup:
                    return _timeout("startup")
                if token != READY:
                    return dict(status="unverified evidence", reason="missing ready")
                # Start before parent-side request validation and serialisation.
                released = time.monotonic()
                timings["startup_ns"] = round((released - initial) * 1e9)
                request = _request(worker)
                remaining = execution - (time.monotonic() - released)
                if remaining <= 0:
                    return _timeout("execution")
                timings["request_released"] = True
                try:
                    raw, _ = proc.communicate(input=request, timeout=remaining)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.communicate()
                    return _timeout("execution")
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
                reader.join()
    elapsed = time.monotonic() - released
    timings["execution_ns"] = round(elapsed * 1e9)
    if elapsed >= execution:
        return _timeout("execution")
    if proc.returncode == 2:
        return dict(status="evaluation unavailable", reason="unsupported_runtime")
    if proc.returncode or len(raw) > worker.WIRE_BYTES:
        return dict(status="evaluation unavailable", reason="worker_failure")
    return _classify(worker, json.loads(raw))


def trial(clock, delay="none", *, startup=STARTUP, execution=EXECUTION):
    if (clock not in ("original", "split") or delay not in ("none", "before", "after") or
            not 0 < startup <= STARTUP or not 0 < execution <= EXECUTION or
            clock == "original" and (delay == "after" or execution != EXECUTION)):
        raise ValueError("Unsupported diagnostic configuration")
    timings = dict(clock=clock, delay=delay, startup_ns=None, execution_ns=None,
                   request_released=False if clock == "split" else None)
    began = time.perf_counter_ns()
    try:
        worker = _worker()
        if clock == "original":
            result = _original(worker, delay)
            if result.get("reason") == "timeout":
                result["timeout_phase"] = "combined"
        else:
            result = _split(worker, delay, timings, startup, execution)
    except (InterruptedError, KeyboardInterrupt, EOFError):
        result = dict(status="interrupted evaluation", reason="interrupted")
    except (OSError, subprocess.SubprocessError):
        result = dict(status="evaluation unavailable", reason="worker_failure")
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError):
        result = dict(status="unverified evidence", reason="worker or result mismatch")
    return dict(timings, **result, total_ns=time.perf_counter_ns() - began)


def experiment():
    # Fixed order, no retries. Negative controls are separate from ordinary trials.
    plan = [(a, "none") for a in ("original","split","split","original","original","split")]
    plan += [("original","before"), ("split","before"), ("split","after")]
    runs = []
    for clock, delay in plan:
        row = trial(clock, delay)
        expected = "combined" if (clock,delay)==("original","before") else (
            "execution" if (clock,delay)==("split","after") else None)
        row["expected_timeout"] = expected
        row["as_designed"] = (row["status"]=="verified success" if expected is None else
                              row.get("reason")=="timeout" and row.get("timeout_phase")==expected)
        runs.append(row)
        if row["status"]=="interrupted evaluation":
            break
    statistics_ns = {}
    for clock in ("original","split"):
        values = [r["total_ns"] for r in runs if r["clock"] == clock and r["delay"] == "none"
                  and r["status"] == "verified success"]
        statistics_ns[clock] = (dict(min=min(values),median=statistics.median(values),max=max(values))
                                if len(values)==3 else None)
    defects = [r["status"] for r in runs if not r["as_designed"]]
    code = (3 if any(status not in ("verified success","verified failure") for status in defects)
            else 1 if defects else 0)
    return dict(version=VERSION, exit=code, planned=len(plan), runs=runs, ordinary_total_ns=statistics_ns,
                source_sha256=PIN, python=platform.python_version(), sqlite=sqlite3.sqlite_version,
                system=platform.system(), machine=platform.machine(), logical_cpu_count=os.cpu_count(),
                startup_limit_s=STARTUP, execution_limit_s=EXECUTION, injection_s=DELAY,
                query=SQL, task=TASK, fixtures=FIXTURES, requests=0)


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--child" and sys.argv[2] in ("none","before","after"):
        raise SystemExit(_child(sys.argv[2]))
    if len(sys.argv)!=1:
        raise SystemExit(2)
    report=experiment()
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(report["exit"])
