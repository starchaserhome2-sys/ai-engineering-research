"""Revision-bound evidence, public response admission and two independent readings."""
from contextvars import ContextVar
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from .repository import engine, sha, tree_id, pins, decode, validate, frozen, encoded
from . import judge, observations
from .catalog import issue, signed
from .judge_guest import native_arch

VERSION = "relay-receipt/1.1"
SUCCESS, FAIL = "verified success", "verified failure"
MISSING, INCOMPLETE = "evaluation unavailable", "evaluation incomplete"
UNVERIFIED, INTERRUPTED = "unverified evidence", "interrupted evaluation"
UNASSESSED = "unassessed implementation"
_WORKER = ContextVar("worker", default=None)


def host():
    machine=native_arch()
    if sys.platform=="win32":
        # The worker has no PROCESSOR_* environment. Do not use cached WMI fallbacks.
        import ctypes
        buf=ctypes.create_string_buffer(64)
        ctypes.windll.kernel32.GetNativeSystemInfo(ctypes.byref(buf))
        offset=8+3*ctypes.sizeof(ctypes.c_void_p)+12
        cpu="{} level {} revision {}".format(machine,int.from_bytes(buf.raw[offset:offset+2],"little"),
                                         int.from_bytes(buf.raw[offset+2:offset+4],"little"))
    else:
        cpu=platform.processor() or machine
    return {"python":platform.python_version(),"sqlite":sqlite3.sqlite_version,
            "system":"Windows" if sys.platform=="win32" else platform.system(),"machine":machine,
            "cpu_count":os.cpu_count(),"processor":cpu}


def binding(tree, task):
    return {"revision":tree_id(tree),"task":task,"engine":engine(),
            "baseline":issue(task)["revision"],"issue":sha(issue(task)),"contract":judge.CONTRACT,"version":VERSION,
            "requirements":sha(judge.manifest(signed(task))), "host":host()}


def _known(mode, name, digest, task):
    cmd=[sys.executable,"-I","-B","-S","-X","utf8",str(Path(__file__).with_name("trusted.py")),
         mode,name,task,digest]
    env={"SystemRoot":os.environ["SystemRoot"]} if os.name=="nt" else {}
    trace=_WORKER.get()
    if trace is not None:
        trace.update(limit_seconds=90,returncode=None)
    with TemporaryDirectory() as tmp:
        env.update(TEMP=tmp,TMP=tmp,TMPDIR=tmp)
        p=subprocess.run(cmd,cwd=tmp,env=env,timeout=90,capture_output=True,stdin=subprocess.DEVNULL)
    if trace is not None:
        trace.update(returncode=p.returncode,bytes=len(p.stdout),stderr_bytes=len(p.stderr))
    if p.returncode:
        raise OSError("Example worker stopped")
    return decode(p.stdout)


def measure(tree, mode, task="L3-12", isolation=None):
    revision=tree_id(validate(tree))
    name=next((k for k,d in pins().items() if d==revision),None)
    if name:
        # Only packaged bytes from the known repository, even for exact content replays.
        return _known(mode,name,revision,task)
    if isolation is None:
        raise OSError("No approved isolation")
    with isolation(tree,public_only=mode!="assessment") as invoke:
        if mode=="assessment":
            from tempfile import TemporaryDirectory
            from .repository import materialize
            with TemporaryDirectory() as d:
                root=Path(d)/"input"
                materialize(tree,root)
                return judge.evaluate(root,task,invoke=invoke)
        return invoke(mode,{"suite":"candidate"} if mode=="tests" else {})


def public(tree, suite="smoke", isolation=None):
    if suite not in ("smoke","tests","demo"):
        raise ValueError("No such public operation")
    rev=tree_id(tree)
    def failed(obs):
        return dict(observation=obs,passed=None,suite=suite,revision=rev)
    try:
        data=measure(tree,suite,isolation=isolation)
    except (KeyboardInterrupt,InterruptedError,EOFError):
        return failed(INTERRUPTED)
    except (OSError,subprocess.SubprocessError,MemoryError):
        return failed(MISSING)
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,RecursionError,OverflowError):
        return failed(INCOMPLETE)
    if type(data) is dict and data.get("ok") is False:
        if (set(data) not in ({"status","ok"},{"status","ok","error"}) or
            ("error" in data and (type(data["error"]) is not str or not data["error"].isidentifier()))):
            return failed(INCOMPLETE)
        if data.get("status")=="interrupted":return failed(INTERRUPTED)
        if data.get("status")=="application_error":
            return {"observation":"public application error","passed":False,"revision":rev}
        if data.get("status")=="unavailable":return failed(MISSING)
    if not observations.valid(suite,{},data):
        return failed(INCOMPLETE)
    if suite=="demo":
        return {"observation":"example","result":data,"revision":rev}
    row={k:data[k] for k in ("tests","failures","errors","skipped","unexpected")}
    passed=row["tests"]>0 and sum(row.values())==row["tests"] and not data["missing"]
    return dict(row,passed=passed,observation="public check only",revision=rev)


def valid_public(row, suite, revision):
    """Also validate at the consuming boundary, including instrumented adapters."""
    if type(row) is not dict:return INCOMPLETE
    status=row.get("observation")
    if status in (INCOMPLETE,MISSING,INTERRUPTED,UNVERIFIED) and row.get("passed") is None:
        return status
    if row.get('revision')!=revision:return INCOMPLETE
    if status=="public application error" and row.get('passed') is False:
        return None if set(row)=={'observation','revision','passed'} else INCOMPLETE
    if suite=="demo":
        return None if (status=="example" and set(row)=={'observation','result','revision'}
                        and observations.valid('demo',{},row.get('result'))) else INCOMPLETE
    keys={'tests','failures','errors','skipped','unexpected'}
    if (status!="public check only" or set(row)!=keys|{'observation','passed','revision'}
            or not all(observations.natural(row[k]) for k in keys)
            or row["passed"] is not (row["tests"]>0 and not any(row[k] for k in keys-{"tests"}))):
        return INCOMPLETE
    return None


def check_vector(report, task):
    expected=judge.manifest(task)
    checks=report["checks"]
    if (report["task"]!=task or report["contract"]!=judge.CONTRACT or not expected or
        len(checks)!=len(expected) or {x["id"]:x["gate"] for x in checks}!=expected
        or any(type(x["pass"]) not in (bool,type(None)) for x in checks)):
        raise ValueError("Coverage mismatch")
    vector={x["id"]:x["pass"] for x in checks}
    computed=judge.gates(checks,task)
    if set(computed)!={"F","N","AF","T"} or sha(computed)!=sha(report["gates"]):
        raise ValueError("Gate mismatch")
    return vector


def seal(row):
    return dict(row,seal=sha(row))


def verify(row):
    return type(row) is dict and row.get("seal")==sha({k:v for k,v in row.items() if k!="seal"})


def differences(a,b,key="$"):
    """Report every changed deterministic path, with types kept distinct."""
    if type(a) is type(b):
        if type(a) is dict:
            return [d for k in sorted(a.keys()|b.keys()) for d in
                    (differences(a[k],b[k],key+"."+k) if k in a and k in b else [key+"."+k])]
        if type(a) is list:
            return ([key+".length"] if len(a)!=len(b) else []) + [
                d for i,(x,y) in enumerate(zip(a,b)) for d in differences(x,y,f"{key}[{i}]")]
        if a==b:return []
    return [key]


def evaluate(tree, task="L3-12", *, proof=None, isolation=None):
    if task=="L3-10":
        raise ValueError("Pending authority requires a decision, not a grade")
    bind=binding(tree,task)
    check_task=signed(task)
    trusted=bind["revision"] in pins().values()
    started=perf_counter_ns()
    diag={"workers":[],"differences":[],"phase":"binding","proof":None}
    data=dict(bind,checks=[],metrics={},gates={k:None for k in ("F","N","AF","T","E")},
              accepted=False,correct=None,eligible=False,observations=[],authority="local practice",
              interrupted=False,execution="packaged replay" if trusted else "isolated guest" if isolation else "isolation required",
              image=None if trusted or not isolation else isolation.image,diagnostic=diag)
    def finish(status,why):
        if status not in (SUCCESS,FAIL):
            # The full reading is retained even for an unscored or conflicting observation.
            for x in data["observations"]:
                try:x["projection"]=judge.projection(x["reading"])
                except (TypeError,ValueError,KeyError,IndexError,AttributeError):pass
        data.update(observation=status,reason=why,elapsed_ns=perf_counter_ns()-started)
        return seal(data)
    if task=="L3-09" and any(tree.get(p)!=s for p,s in frozen("weak").items() if p!="tests/test_repair.py"):
        return finish(UNVERIFIED,"Unauthorised edit to frozen business logic")
    try:
        if proof is not None:
            diag["phase"]="presented proof"
            if not verify(proof):return finish(UNVERIFIED,"Invalid proof identity")
            diag["proof"]=proof["seal"]
            diff=differences(bind,{k:proof.get(k) for k in bind})
            if diff:
                diag["differences"]=diff
                return finish(UNVERIFIED,"Proof belongs to another host or runtime" if all(
                    d.startswith("$.host") for d in diff) else "Proof belongs to another revision, assignment or evaluator")
            try:
                from .adjudication import checked_evidence
                checked_evidence(proof,tree=tree)
                if not proof["eligible"] or proof["gates"]["E"] is not True:
                    raise ValueError()
            except (KeyError,IndexError,AttributeError,TypeError,ValueError,OverflowError,RecursionError):
                return finish(UNVERIFIED,"Proof failed independent reconstruction")
        for i in range(2):
            diag["phase"]=f"reading {i+1}"
            worker=dict(number=i+1,mode=data["execution"],status="started")
            diag["workers"].append(worker)
            tok=_WORKER.set(worker)
            then=perf_counter_ns()
            try:
                report=measure(tree,"assessment",check_task,isolation)
                worker['status']='returned'
            except BaseException as exc:
                worker['status']=type(exc).__name__
                raise
            finally:
                worker['elapsed_ns']=perf_counter_ns()-then
                _WORKER.reset(tok)
            if not observations.wire(report):
                return finish(INCOMPLETE,"Worker response is outside the observation format")
            item={"reading":report,"receipt":sha(report)}
            data["observations"].append(item)
            vector=check_vector(report,check_task)
            item.update(checks=vector,signature=judge.signature(report))
            if report["interrupted"]:
                data["interrupted"]=True
                return finish(INTERRUPTED,"Worker interrupted")
            if not i:
                data.update(checks=report["checks"],metrics=report["metrics"])
                data["gates"].update(report["gates"])
            if None in vector.values() or None in report["gates"].values():
                lost={s for row in report["checks"] for s in row["detail"].get("observations",[]) if isinstance(s,str)}
                reason=UNVERIFIED if "unverified" in lost else INCOMPLETE if "incomplete" in lost else MISSING
                diag["unknown"]=[k for k,p in vector.items() if p is None]
                return finish(reason,"One or more obligations are unknown")
            if not judge.validate(report,check_task,tree=tree,host=bind['host'] if trusted else None):
                return finish(INCOMPLETE,"Inconsistent checks, environment or measurements")
        diag["phase"]="reading agreement"
        one,two=data["observations"]
        diag["differences"]=differences(bind,binding(tree,task))
        if one["signature"]!=two["signature"]:
            diag["differences"]+=differences(judge.projection(one["reading"]),judge.projection(two["reading"]))
        if diag["differences"] or one["signature"]!=two["signature"] or vector!=one["checks"]:
            return finish(INCOMPLETE,"Evidence changed or readings disagree")
        if proof is not None:
            diag["phase"]="proof reproduction"
            old=proof["observations"][0]
            if old["signature"]!=one["signature"] or old["checks"]!=vector:
                diag["differences"]=differences(judge.projection(old["reading"]),judge.projection(one["reading"]))
                diag["prior_projection"]=judge.projection(old["reading"])
                return finish(UNVERIFIED,"Presented proof and fresh measurements disagree")
        if not trusted:
            diag["phase"]="witness"
            return finish(UNVERIFIED,"Untrusted guest measurements require independent witness")
        diag["phase"]="complete"
        data["gates"]["E"]=True
        passed=all(data["gates"].values())
        data.update(accepted=passed,correct=passed,eligible=True)
        return finish(SUCCESS if passed else FAIL,"All obligations met" if passed else "Mandatory check failed")
    except (KeyboardInterrupt,InterruptedError,EOFError):
        data["interrupted"]=True
        return finish(INTERRUPTED,"Evaluation interrupted")
    except (OSError,subprocess.SubprocessError,MemoryError):
        return finish(MISSING,"Local worker or required isolation unavailable")
    except (TypeError,ValueError,KeyError,IndexError,AttributeError,RuntimeError,OverflowError) as exc:
        diag["error"]=type(exc).__name__
        return finish(INCOMPLETE,"Incomplete or contradictory evaluator evidence")
