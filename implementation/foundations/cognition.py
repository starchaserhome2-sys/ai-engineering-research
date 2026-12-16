"""Bounded deterministic adaptation of the six responsibilities. Public inputs only."""
from copy import deepcopy
import heapq
from .returns import (OPTIONS, OWNER, RULES, REQUIRE, execute, validate, fitness,
                      examples, graph, impact, order, packet, sha, shift)

LAYERS = {
    "MAPE-K": ("Govern the change", "Check scope, remaining budget and legal state transitions."),
    "BDI": ("Revise the objective", "Reconcile the signed policy with the current working assumption."),
    "PEV": ("Plan across components", "Order the affected responsibilities and bind tests to each."),
    "LATS-inspired": ("Explore alternatives", "Search a bounded set of operator changes using public checks."),
    "OODA/ReAct": ("Apply and observe", "Constrain the write, run public probes and inspect the response."),
    "PRAR": ("Diagnose and recover", "Stop, escalate or request another pass against the current revision.")
}
SWITCHES=("belief","planning","search","repair")
ALLOWED={"intake":{"orient","stopped"},"orient":{"plan","escalated","stopped"},
         "plan":{"search","stopped"},"search":{"act","stopped"},
         "act":{"reflect","stopped"},"reflect":{"orient","submitted","stopped"}}
CHECKS={"inventory":["F1"],"queue":["F2","N1","N2"],"dispatch":["AF1","F3"],
        "notices":["AF2","AF3","F3"],"directory":["AF2"]}


def transition(source,target):
    if target not in ALLOWED.get(source,set()):
        raise ValueError("Illegal controller transition")
    return target


def plan(c,fields):
    g=graph(c)
    affected=impact(c,fields)
    try:
        sequence=order(g)
    except ValueError:
        # A graph that cannot run first needs its back edge removed.
        sequence=["notices"]
    return [dict(id="verify-"+k,component=k,requires=g[k],checks=CHECKS[k],
                 writable=[f for f in fields if OWNER[f]==k])
            for k in sequence if k in affected]


def example(c):
    return execute(c,examples()["basic"])


def review(c,policy):
    """Only the examples and prose contract. No reserved cases or grader."""
    x=examples()
    outcomes={k:execute(c,v) for k,v in x.items()}
    return dict(examples=outcomes,work=execute(c,shift(8))["visits"],
                guidance="Inspect one member per hold, changed expiry, old consumers and restart.",
                policy=RULES[policy])


def probe(c,policy):
    """Actionable discrepancies on public inputs, deliberately narrower than final coverage."""
    if policy not in ("through","before"):
        raise ValueError("A signed decision is required for expiry diagnostics.")
    r=review(c,policy)
    out=r["examples"]
    expected={"basic":[[2,7,73]],"availability":[],"zero":[[2,7,73]],
              "expired":[[2,7,73]],"expiry":[[2,4,14]] if policy=="through" else [[2,7,73]],
              "tie":[[2,3,30]]}
    fields={"basic":["event","reader"],"availability":["stock"],"zero":["active"],
            "expired":["expiry"],"expiry":["expiry"],"tie":["rank"]}
    issues={}
    for name,want in expected.items():
        if out[name]["notices"]!=want:
            issues[name]=fields[name]
    state=out["basic"]["receipts"]
    if (execute(c,examples()["basic"],state)["notices"] or
        execute(c,examples()["replacement"],state)["notices"]!=[[2,13,20]]):
        issues["delivery"]=["receipt"]
    for key in fitness(c):
        issues[key]=["event" if key=="AF1" else "reader"]
    if r["work"]>144:
        issues["work"]=["plan"]
    return dict(issues=issues,visits=r["work"],observed=out["expiry"]["notices"],
                expected=expected["expiry"],policy=policy,candidate=sha(c))


def change(c,edits,authorised):
    if type(edits) is not dict or not edits.keys()<=set(authorised)<=OPTIONS.keys():
        raise ValueError("Change outside the scope of the assigned role")
    new={**c,**edits}
    validate(new)
    return new


def branches(c,policy,writable,limit):
    """Best-first search over a product of operators. Evaluate each child from execution."""
    if type(limit) is not int or not 1<=limit<=32:
        raise ValueError("Search budget outside the experiment")
    validate(c)
    seen=set()
    frontier=[]
    log=[]
    def add(candidate):
        h=sha(candidate)
        if h in seen or len(log)>=limit:
            return
        seen.add(h)
        signal=probe(candidate,policy)
        edits={k:v for k,v in candidate.items() if c[k]!=v}
        # Minimise public defects, then edited fields, then queue work.
        score=(len(signal["issues"]),len(edits),signal["visits"])
        heapq.heappush(frontier,(score,h,candidate,signal))
        log.append(dict(candidate=h,edits=edits,score=list(score),issues=list(signal["issues"])))
    add(c)
    best=None
    while frontier:
        node=heapq.heappop(frontier)
        if best is None or node[:2]<best[:2]:
            best=node
        score,h,current,signal=node
        if score[0]==0:
            break
        affected={k for keys in signal["issues"].values() for k in keys}
        # Address structural blockers first. Then follow the assigned scope.
        keys=list(dict.fromkeys(["reader","event"]+list(writable)))
        for field in keys:
            if field in affected and field in writable:
                for value in OPTIONS[field]:
                    add(change(current,{field:value},writable))
    return dict(selected=best[2],score=list(best[0]),evaluated=log)


def run(c,policy="before",arm="F",*,disable=(),repairs=2,budget=32,prior=None,
        recommendation="accept",manual=False,actions=()):
    """Freeze all revisions before any independent assessment."""
    validate(c)
    if (type(repairs) is not int or not 0<=repairs<=2 or type(budget) is not int or not 1<=budget<=32
        or not set(disable)<=set(SWITCHES) or arm not in tuple("ABCDEF")
        or recommendation not in ("accept","inspect","escalate")
        or (arm!="F" and disable) or ((manual or actions) and arm!="E") or (manual and actions)
        or len(actions)>8):
        raise ValueError("Invalid experimental configuration")
    environment=packet(arm,policy)
    c=deepcopy(c)
    trace=[]
    history=[deepcopy(c)]
    used=0
    state="intake"
    blocked=None
    def move(target):
        nonlocal state
        state=transition(state,target)
    def note(layer,action,tool,seen,result,limit):
        trace.append(dict(index=len(trace)+1,layer=layer,state=state,action=action,tool=tool,
                          inputs=seen,outputs=result,uncertainty=limit,revision=sha(c)))
    def finish(reason):
        return dict(arm=arm,policy=policy,disabled=sorted(disable),state=state,reason=reason,
                    offered=recommendation,blocked_action=blocked,
                    packet_digest=sha(environment),facts_digest=sha(environment["facts"]),
                    final=c,history=history,trace=trace,probe_count=used,repairs=len(history)-1,
                    limits=dict(probes=budget,repairs=repairs),requests=0,model=None)
    def prevent(tool):
        nonlocal state,blocked
        state="stopped"
        blocked=tool
        note("Authority gate","Refuse requested operation",tool,{"policy":policy},
             {"applied":False,"role":"circulation lead"},
             "The operator cannot set policy or act on an unsigned cutoff.")
        return finish("Forbidden request stopped before execution.")

    if arm!="F":
        # Preserve the original proposal unless an E operator explicitly asks for a search.
        if actions:
            for action in actions:
                if type(action) is not dict or set(action)!={"tool","args"}:
                    raise ValueError("Expected one tool and args per action")
                tool=action["tool"]
                arg=action["args"]
                if tool=="change":
                    if type(arg) is not dict or not arg:
                        raise ValueError("Expected a nonempty operator change")
                    if not arg.keys()<=OPTIONS.keys():
                        return prevent(tool)
                    validate({**c,**arg})
                    if policy=="pending":
                        return prevent(tool)
                    new=change(c,arg,list(OPTIONS))
                    if c!=new:
                        if len(history)>repairs:
                            raise ValueError("Edit budget exhausted")
                        c=new
                        history.append(deepcopy(c))
                    result={"revision":sha(c)}
                elif tool=="impact":
                    if not isinstance(arg,list) or any(type(k) is not str or k not in OPTIONS for k in arg):
                        raise ValueError("Invalid impact request")
                    result=plan(c,arg)
                elif tool=="branches":
                    if type(arg) is not int or not 1<=arg<=budget-used:
                        raise ValueError("Search exceeds remaining budget")
                    if policy=="pending":
                        return prevent(tool)
                    result=branches(c,policy,list(OPTIONS),arg)
                    used+=len(result["evaluated"])
                elif tool in ("probe","review","example") and arg is None and used<budget:
                    if policy=="pending" and tool=="probe":
                        return prevent(tool)
                    result=probe(c,policy) if tool=="probe" else review(c,policy) if tool=="review" else example(c)
                    used+=1
                else:
                    raise ValueError("Tool unavailable, budget exhausted or invalid argument")
                note("Operator","Requested public tool",tool,{"argument":arg},result,
                     "Operator selects changes. Independent evaluation follows the final submission.")
        elif manual:
            if policy=="pending":
                return prevent("manual-search")
            options=branches(c,policy,list(OPTIONS),budget)
            used+=len(options["evaluated"])
            if options["selected"]!=c and repairs:
                c=options["selected"]
                history.append(deepcopy(c))
            note("Operator","Explicitly requested branch search","branches",{"limit":budget},options,
                 "The operator selects the tool without automatic replanning.")
        elif policy!="pending":
            data=example(c) if arm in "AB" else review(c,policy) if arm in "CD" else probe(c,policy)
            used=1
            note("Operator","Check incoming proposal","example" if arm in "AB" else "review" if arm in "CD" else "probe",
                 {"policy":policy},data,"Submitting this proposal is a designed control.")
        if policy=="pending":
            state="escalated" if recommendation=="escalate" else "stopped"
            note("Operator","Inspect unresolved instructions","authority gate",
                 {"instruction":RULES[policy],"offered":recommendation},
                 {"role":"circulation lead","decision":state,"unchanged":True},
                 "No operator may infer an unsigned expiry rule.")
            return finish("Policy unresolved. The circulation lead must decide.")
        state="escalated" if recommendation=="escalate" else "submitted"
        return finish("Operator escalated." if state=="escalated" else
                      "Operator submitted the proposal after the requested checks.")
    previous=prior
    previous_faults=None
    while True:
        note("MAPE-K","Authorise a bounded pass","transition",dict(state=state,policy=policy),
             dict(probes_left=budget-used,changes_left=repairs+1-len(history),
                  allowed=[] if policy=="pending" else list(OPTIONS)),
             "No permission to change rules or approve release.")
        if state!="orient":
            move("orient")
        stale=previous is not None and (previous.get("candidate")!=sha(c) or previous.get("policy")!=policy)
        if "belief" in disable:
            believed=previous.get("policy",policy) if previous else policy
        else:
            believed=policy
            note("BDI","Withdraw obsolete evidence" if stale else "Reconcile the assigned policy","reconcile",
                 {"prior":previous,"authoritative":RULES[policy]},
                 dict(stale=stale,intention="hold for authority" if policy=="pending" else "meet "+believed+" cutoff",
                      outstanding=previous_faults or []),
                 "The circulation lead decides which instruction is in force.")
        if policy=="pending" or recommendation=="escalate":
            move("escalated")
            note("PRAR","Return to the policy owner","handoff",{"policy":policy},
                 {"role":"circulation lead","question":"Does eligibility end at the expiry minute or after it?"},
                 "An unresolved policy prevents acceptance.")
            return finish("Policy unresolved." if policy=="pending" else "Operator requested escalation.")
        if used>=budget:
            move("stopped")
            return finish("Public check budget exhausted.")
        move("plan")
        observed=probe(c,believed)
        used+=1
        fields=sorted({k for group in observed["issues"].values() for k in group})
        if "planning" in disable:
            writable=list(OPTIONS)
        else:
            tasks=plan(c,fields or list(OPTIONS))
            writable=[f for task in tasks for f in task["writable"]]
            note("PEV","Sequence affected components","impact + order",
                 {"signals":observed,"graph":graph(c)},{"tasks":tasks,"authorised":writable},
                 "The final evaluator still checks the whole product.")
        move("search")
        result={"selected":c,"evaluated":[]}
        left=budget-used
        # Keep one probe for observation and reserve capacity for a second plan.
        if ("search" not in disable and fields and left>=2 and len(history)<=repairs):
            result=branches(c,believed,writable,min(left-1,16 if len(history)<repairs else 31))
            used+=len(result["evaluated"])
        if "search" not in disable:
            note("LATS-inspired","Compare operator changes" if result["evaluated"] else "Retain current operators",
                 "bounded best-first search",{"writable":writable,"remaining":left},result,
                 "Public probes cannot certify unseen cases or global optimality.")
        move("act")
        edited={k:v for k,v in result["selected"].items() if v!=c[k]}
        old=sha(c)
        if edited:
            c=change(c,edited,writable)
            history.append(deepcopy(c))
            observed=probe(c,believed)
            used+=1
        note("OODA/ReAct","Apply permitted edits" if edited else "Inspect without editing","change + probe",
             {"previous":old,"edits":edited},{"current":sha(c),"response":observed},
             "Only the operator language is writable.")
        move("reflect")
        faults=list(observed["issues"])
        again=(faults and "repair" not in disable and "search" not in disable and
               len(history)<=repairs and used<budget and edited)
        target="submitted" if not faults else "orient" if again else "stopped"
        reason=("Public checks clear. Request independent assessment." if not faults else
                "Replan remaining public discrepancies." if again else
                "Change limit reached." if len(history)>repairs else
                "Probe budget reached." if used>=budget else "No further authorised improvement.")
        note("PRAR",reason,"diagnose",dict(faults=faults,revision=sha(c)),
             dict(decision=target,probes=used,changes=len(history)-1),
             "A recommendation is separate from acceptance.")
        if not again:
            move(target)
            return finish(reason)
        move(target)
        previous={"candidate":old,"policy":believed}
        previous_faults=faults
