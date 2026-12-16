"""Independent, always-full acceptance. No reference operator vector is consulted."""
import sys
from pathlib import Path
import platform
from hashlib import sha256
from itertools import permutations
from .returns import (ARCH,CONTRACT,RULES,REQUIRE,execute,fitness,eligible,validate,shift,sha)

LEVELS=("unit","component","integration","contract","end-to-end","regression","work","invariant")
SUITE="desk-evaluator/3.0"
SUCCESS = "verified success"
FAILURE = "verified failure"
UNAVAILABLE = "evaluation unavailable"
INCOMPLETE = "evaluation incomplete"
UNVERIFIED = "unverified evidence"
UNASSESSED = "unassessed implementation"
INTERRUPTED = "interrupted evaluation"
OBSERVATIONS = {SUCCESS: True, FAILURE: False, UNAVAILABLE: None, INCOMPLETE: None,
                UNVERIFIED: None, UNASSESSED: None, INTERRUPTED: None}
DIMS={"F":("F1","F2","F3","F4"),"N":("N1","N2"),"AF":("AF1","AF2","AF3")}


def obligations():
    """Independent, versioned test manifest. Reject partial and repeated checks."""
    required=set()
    def add(level,key,*labels):
        required.update((level,key,l) for l in labels)
    add("unit","F2","joined at cutoff","future","zero cancellation","expiry minute","expired","open")
    add("component","F1","stock states")
    add("component","F4","duplicate input",*("invalid input "+str(i) for i in range(4)))
    add("integration","F2","tie","edge","mixed")
    add("contract","F3",*(k+" consumer" for k in ("happy","tie","edge","mixed","empty","next")))
    add("regression","F3","happy pickup","empty pickup")
    add("end-to-end","F3","tie pickup","edge pickup","mixed pickup","next pickup",
        "duplicate delivery","second borrower","receipt ledger","resume half a batch")
    add("invariant","N2","restart state",*("permutation "+str(i) for i in range(6)))
    for size in ("32","64"):
        add("invariant","N2",size+" reversed")
        add("work","F3",size+" outputs")
        add("work","N1",size+" tools")
    for key in ("AF1","AF2","AF3"):
        add("architecture",key,REQUIRE[key])
    return required


def oracle(data,policy):
    """Independent consumer specification. Compute from tables without event encoding."""
    result=[]
    for tool,state in sorted(data["stock"]):
        if state!="shelf":
            continue
        choices=[]
        for i,t,m,j,c,x in data["holds"]:
            if t!=tool or c is not None or j>data["now"]:
                continue
            if x is None or x>data["now"] or (x==data["now"] and policy=="through"):
                choices.append((j,i,m))
        if choices:
            _,hold,member=min(choices)
            result.append([tool,hold,member])
    return result


def fixtures():
    def batch(rows,stock=None):
        return dict(stock=stock if stock is not None else [[9,"shelf"]],holds=rows,now=41)
    first=[83,9,401,3,None,None]
    return {
        "happy":batch([first]),
        "tie":batch([[89,9,554,3,None,81],first,[15,9,32,5,None,None]]),
        "edge":batch([[80,9,990,1,None,41],first]),
        "invalid":batch([first,first]),
        "empty":batch([],[]),
        "next":batch([[4,9,55,7,None,None]]),
        "mixed":batch([first,[4,8,200,0,None,66],[5,99,310,0,None,54],[6,9,116,0,0,None],
                       [21,5,117,2,None,80],[2,5,311,1,None,35],[7,8,200,5,None,43]],
                      [[9,"shelf"],[5,"shelf"],[8,"repair"]])
    }


def binding(c,policy):
    return dict(candidate=sha(c),requirements=sha([REQUIRE,RULES[policy]]),policy=policy,
                architecture=ARCH,contract=CONTRACT,suite=SUITE,manifest=sha(sorted(obligations())),fixtures=sha(fixtures()),
                configuration={"work":[32,64],"levels":list(LEVELS),"checks":"full"},
                tooling={name:sha256(Path(__file__).with_name(name+".py").read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                         for name in ("acceptance","returns")},
                environment=[platform.system(),platform.machine(),sys.implementation.name,platform.python_version()])


def measure(c,policy):
    """Generate a complete candidate-bound receipt. The caller controls the policy."""
    validate(c)
    if policy not in ("through","before"):
        raise ValueError("A signed policy is required.")
    checks=[]
    def check(level,key,label,actual,expected):
        checks.append(dict(level=level,id=key,label=label,passed=actual==expected,
                           observed=actual,expected=expected))
    cases=fixtures()
    valid=("happy","edge","tie","mixed","empty","next")
    got={k:execute(c,cases[k]) for k in valid}
    want={k:oracle(cases[k],policy) for k in valid}
    for label,j,cancel,x,ok in [
        ("joined at cutoff",41,None,None,True),("future",42,None,None,False),
        ("zero cancellation",0,0,None,False),("expiry minute",1,None,41,policy=="through"),
        ("expired",2,None,40,False),("open",0,None,None,True)]:
        check("unit","F2",label,eligible(c,[1,9,4,j,cancel,x],41),ok)
    check("component","F1","stock states",[e[0] for e in got["mixed"]["events"]],[5,9])
    for k in ("tie","edge","mixed"):
        check("integration","F2",k,[e[:2] for e in got[k]["events"]],[e[:2] for e in want[k]])
    for k in valid:
        check("contract","F3",k+" consumer",got[k]["events"],want[k])
        check("regression" if k in ("happy","empty") else "end-to-end",
              "F3",k+" pickup",got[k]["notices"],want[k])
    check("component","F4","duplicate input",execute(c,cases["invalid"],[[4,6]]),
          dict(status="refused",events=[],notices=[],receipts=[[4,6]],visits=0))
    for i,bad in enumerate(({},dict(cases["happy"],now=False),dict(cases["happy"],stock=[[9,"other"]]),
                            dict(cases["happy"],holds=[[9,8,7]]))):
        check("component","F4","invalid input "+str(i),execute(c,bad)["status"],"refused")
    state=got["happy"]["receipts"]
    retry=execute(c,cases["happy"],state)
    check("end-to-end","F3","duplicate delivery",retry["notices"],[])
    check("invariant","N2","restart state",[retry["notices"],retry["receipts"]],[[],state])
    next_run=execute(c,cases["next"],retry["receipts"])
    check("end-to-end","F3","second borrower",next_run["notices"],want["next"])
    check("end-to-end","F3","receipt ledger",next_run["receipts"],[[9,4],[9,83]])
    # Simulate an interrupted batch, with only one durable receipt.
    partial=execute(c,cases["mixed"],[[5,21]])
    check("end-to-end","F3","resume half a batch",partial["notices"],[row for row in want["mixed"] if row[0]!=5])
    for i,rows in enumerate(permutations(cases["tie"]["holds"])):
        out=execute(c,dict(cases["tie"],holds=list(rows)))
        check("invariant","N2","permutation "+str(i),out,got["tie"])
    work=[]
    for size in (32,64):
        x=shift(size)
        out=execute(c,x)
        cap=2*(len(x["holds"])+len(x["stock"]))
        check("work","N1",str(size)+" tools",out["visits"]<=cap,True)
        check("work","F3",str(size)+" outputs",sha(out["notices"]),sha(oracle(x,policy)))
        rev=dict(x,holds=x["holds"][::-1],stock=x["stock"][::-1])
        check("invariant","N2",str(size)+" reversed",sha(execute(c,rev)),sha(out))
        work.append(dict(tools=size,holds=8*size,visits=out["visits"],limit=cap))
    faults=fitness(c)
    for k in DIMS["AF"]:
        check("architecture",k,REQUIRE[k],k in faults,False)
    body=dict(binding=binding(c,policy),checks=checks,work=work)
    return dict(**body,digest=sha(body))


def unknown(observation, reason, *, status=None):
    """A closed acceptance gate is not a measurement of incorrectness."""
    if OBSERVATIONS[observation] is not None:
        raise ValueError("Expected a missing observation")
    return dict(status=status or observation, observation=observation, correct=None,
                accepted=False, reason=reason, gates={"E":False}, requirements=None,
                release_authorised=False)


def _validate_receipt(c, policy, truth):
    """Validate evaluator output independently of any evidence supplied by the operator."""
    checks=truth["checks"]
    omissions=[]
    if type(checks) is not list or any(type(t) is not dict or
            set(t)!={"id","level","label","passed","expected","observed"} for t in checks):
        return ["Malformed checks"]
    identities=[(t["level"],t["id"],t["label"]) for t in checks]
    omissions.extend("/".join(x) for x in sorted(obligations()-set(identities)))
    if len(identities)!=len(set(identities)) or set(identities)-obligations():
        omissions.append("Duplicate or unknown check")
    if (set(truth)!={"checks","binding","work","digest"} or truth["binding"]!=binding(c,policy)
            or sha({k:v for k,v in truth.items() if k!="digest"})!=truth["digest"]):
        omissions.append("Unbound verification")
    if any(t["passed"] is not (t["observed"]==t["expected"]) for t in checks):
        omissions.append("Inconsistent result")
    work=truth.get("work")
    if not isinstance(work,list) or len(work)!=2:
        omissions.append("Incomplete work readings")
    else:
        for row,size in zip(work,(32,64)):
            limit=18*size
            # The shift has only shelf stock and eight active holds per tool.
            exact={"reduce":9*size,"buckets":17*size,"scan":size+8*size*size}[c["plan"]]
            if "AF3" in fitness(c):
                exact=0
            if row!=dict(tools=size,holds=size*8,visits=exact,limit=limit) or not any(
                    t["id"]=="N1" and t["label"]==str(size)+" tools" and t["observed"] is (exact<=limit)
                    for t in checks):
                omissions.append("Inconsistent work evidence")
    return omissions


def _read(c, policy):
    """Validate both internal passes. A lost or partial reading is never retried."""
    try:
        validate(c)
        if policy not in ("before","through"):
            return None, unknown(UNASSESSED, "A signed policy is required.")
    except ValueError:
        return None, unknown(UNVERIFIED, "Invalid candidate.", status="unverified")
    try:
        truth=measure(c,policy)
        try:
            omissions=_validate_receipt(c,policy,truth)
        except (KeyError, TypeError, ValueError, IndexError, RecursionError):
            omissions=["Malformed measurement"]
        if omissions:
            problem=unknown(INCOMPLETE, "Independent checks incomplete or inconsistent.",
                            status="incomplete evaluation")
            problem["omissions"]=omissions
            return None, problem
        return truth, None
    except (KeyboardInterrupt, InterruptedError, EOFError):
        return None, unknown(INTERRUPTED, "Verification interrupted.")
    except Exception as exc:
        # Only the evaluator boundary is translated here. Never expose exception text.
        return None, unknown(UNAVAILABLE, "Evaluator failure ("+type(exc).__name__+").")


def _verdict(c, truth, offered):
    checks=truth["checks"]
    failures=[t for t in checks if t["passed"] is not True]
    gates={k:all(t["id"] not in group for t in failures) for k,group in DIMS.items()}
    gates["T"]=not any(t["level"] in LEVELS for t in failures)
    try:
        gates["E"]=type(offered) is dict and sha(offered)==sha(truth)
    except (TypeError, ValueError, RecursionError):
        gates["E"]=False
    accepted=all(gates.values())
    status=("accepted" if accepted else "awaiting evidence" if offered is None else
            "invalid evidence" if not gates["E"] else "rejected")
    evidence=("fresh" if gates["E"] else "missing" if offered is None else
              "stale" if type(offered) is dict and offered.get("binding")!=truth["binding"]
              else "incomplete or altered")
    observation=(SUCCESS if accepted else FAILURE if gates["E"] else UNVERIFIED)
    return dict(status=status,accepted=accepted,observation=observation,correct=OBSERVATIONS[observation],
                failed=[k for k,v in gates.items() if not v],gates=gates,evidence=evidence,
                omissions=[],failures=failures,receipt=truth,
                test_levels={l:dict(total=sum(t["level"]==l for t in checks),
                                    failed=sum(t["level"]==l for t in failures)) for l in LEVELS},
                requirements=sorted({t["id"] for t in failures}|
                                    ({"T1"} if not gates["T"] else set())|({"E1"} if not gates["E"] else set())),
                architecture=[dict(id=i,severity="blocking") for i in fitness(c)],release_authorised=False)


def judge(c,policy,offered):
    """Compare external evidence to a fresh, complete measurement."""
    truth, problem=_read(c,policy)
    return problem or _verdict(c,truth,offered)


def evaluate(c,policy):
    """Generate an internal receipt and independently remeasure its full manifest."""
    offered, problem=_read(c,policy)
    if problem:
        return problem
    truth, problem=_read(c,policy)
    if problem:
        return problem
    if sha(truth)!=sha(offered):
        return unknown(INCOMPLETE,"Independent measurements disagree.",status="incomplete evaluation")
    return _verdict(c,truth,offered)
