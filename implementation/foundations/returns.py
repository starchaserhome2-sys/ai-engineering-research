"""A bounded operator language for the return desk. No code or queries from a candidate."""
import hashlib
import json
from collections import defaultdict
from copy import deepcopy

OPTIONS = {
    "stock": ["listed", "shelf"],
    "active": ["falsy", "null"],
    "expiry": ["through", "before", "ignore"],
    "rank": ["arrival", "fifo", "number"],
    "plan": ["scan", "buckets", "reduce"],
    "event": ["compact", "v1", "swap"],
    "reader": ["event", "directory", "callback"],
    "receipt": ["tool", "allocation", "volatile", "batch"],
}
OWNER = dict(stock="inventory", active="queue", expiry="queue", rank="queue",
             plan="queue", event="dispatch", reader="notices", receipt="notices")
CONTRACT = "allocation/1"
ARCH = "ports/2"
START = dict(stock="listed", active="falsy", expiry="ignore", rank="arrival",
             plan="scan", event="compact", reader="event", receipt="tool")
RULES = {
    "through": "Signed 1. Include the expiration minute.",
    "before": "Signed 2. Exclude the expiration minute.",
    "pending": "Two conflicting instructions. No signed replacement from the circulation lead."
}
REQUIRE = {
    "F1": "Only shelf stock. Ignore missing tools.",
    "F2": "Joined by now, cancellation null, unexpired. First joined then lowest ID. One per tool in tool order.",
    "F3": "Deliver [tool, hold, member] once per allocation across restarts and reassignments.",
    "F4": "Reject malformed batches including ID conflicts atomically.",
    "N1": "Queue visits at most 2*holds + 2*tools at 32 and 64 tools, each with 8 holds.",
    "N2": "Deterministic under reordering and replay.",
    "AF1": "Preserve allocation/1, three ordered integers.",
    "AF2": "Notices consume the event and receipts only.",
    "AF3": "Acyclic. Use only the permitted operators.",
    "T1": "All required levels must run and pass.",
    "E1": "Complete evidence from this revision and policy required."
}
GUIDE = {
    "stock": "listed accepts any listed state. shelf filters by state.",
    "active": "falsy treats zero as absent. null requires no cancellation.",
    "expiry": "through includes the endpoint. before excludes it. ignore skips expiry.",
    "rank": "arrival trusts input order. fifo uses (joined, id). number takes lowest ID.",
    "plan": "scan per tool, group then rank in buckets, or reduce to a running best per tool.",
    "event": "compact drops member. v1 carries [tool,hold,member]. swap exchanges hold and member.",
    "reader": "event reads published fields. directory looks up a member. callback calls upstream.",
    "receipt": "tool suppresses later allocations. allocation persists (tool,hold). volatile loses state. batch skips a whole batch on any recorded allocation."
}

def sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()


def validate(candidate):
    if (type(candidate) is not dict or candidate.keys()!=OPTIONS.keys()
        or any(type(v) is not str or v not in OPTIONS[k] for k,v in candidate.items())):
        raise ValueError("Candidate must contain exactly eight permitted operator selections.")


def graph(c):
    """Edges point to prerequisites. The callback would create a forbidden cycle."""
    g = {"inventory": [], "queue": ["inventory"], "dispatch": ["queue"],
         "notices": ["dispatch"], "directory": []}
    if c["reader"]=="directory":
        g["notices"].append("directory")
    elif c["reader"]=="callback":
        g["queue"].append("notices")
    return g


def order(g):
    done=[]
    while len(done)<len(g):
        ready=sorted(n for n,deps in g.items() if n not in done and set(deps)<=set(done))
        if not ready:
            raise ValueError("Cyclic or missing dependency")
        done.extend(ready)
    return done


def impact(c, fields):
    g=graph(c)
    changed={OWNER[k] for k in fields}
    while True:
        downstream=changed|{k for k,v in g.items() if changed.intersection(v)}
        if downstream==changed:
            return sorted(changed)
        changed=downstream


def fitness(c):
    validate(c)
    violations=[]
    if c["event"]!="v1":
        violations.append("AF1")
    if c["reader"]!="event":
        violations.append("AF2")
    try:
        order(graph(c))
    except ValueError:
        violations.append("AF3")
    return violations


def valid(data):
    # Rows: stock (id,state), hold (id,tool,member,joined,cancelled,expires).
    def num(x):
        return type(x) is int and 0<=x<=10**9
    if type(data) is not dict or data.keys()!={"stock","holds","now"} or not num(data["now"]):
        return False
    for k,n in (("stock",2),("holds",6)):
        rows=data[k]
        if type(rows) is not list or len(rows)>(128 if k=="stock" else 1024):
            return False
        seen=set()
        for r in rows:
            if type(r) is not list or len(r)!=n or not num(r[0]) or r[0] in seen:
                return False
            seen.add(r[0])
            if k=="stock":
                if r[1] not in ("shelf","out","repair"):
                    return False
            elif not all(map(num,r[1:4])) or any(x is not None and not num(x) for x in r[4:]):
                return False
    return True


def eligible(c,row,now):
    _,_,_,joined,cancel,end=row
    if joined>now or (cancel is not None if c["active"]=="null" else bool(cancel)):
        return False
    return end is None or c["expiry"]=="ignore" or (now<=end if c["expiry"]=="through" else now<end)


def execute(c,data,previous=()):
    validate(c)
    if not valid(data):
        return dict(status="refused",events=[],notices=[],receipts=list(previous),visits=0)
    if "AF3" in fitness(c):
        return dict(status="cycle refused",events=[],notices=[],receipts=list(previous),visits=0)
    tools=sorted(t for t,state in data["stock"] if state=="shelf" or c["stock"]=="listed")
    visits=len(data["stock"])
    active=lambda h: eligible(c,h,data["now"])
    rank={"arrival":lambda h:0,"fifo":lambda h:(h[3],h[0]),"number":lambda h:h[0]}[c["rank"]]
    groups=defaultdict(list)
    winners={}
    if c["plan"]=="scan":
        for t in tools:
            visits+=len(data["holds"])
            winners[t]=min((h for h in data["holds"] if h[1]==t and active(h)),key=rank,default=None)
    else:
        for h in data["holds"]:
            visits+=1
            if not active(h):
                continue
            t=h[1]
            if c["plan"]=="buckets":
                groups[t].append(h)
            elif t not in winners or rank(h)<rank(winners[t]):
                winners[t]=h
        if c["plan"]=="buckets":
            for t in tools:
                visits+=len(groups[t])
                winners[t]=min(groups[t],key=rank,default=None)
    events=[]
    for t in tools:
        h=winners.get(t)
        if h:
            events.append({"v1":[t,h[0],h[2]],"compact":[t,h[0]],
                           "swap":[t,h[2],h[0]]}[c["event"]])
    directory={h[0]:h[2] for h in data["holds"]} if c["reader"]=="directory" else {}
    state=set(map(tuple,previous)) if c["receipt"]!="volatile" else set()
    notices=[]
    # A plausible but faulty optimisation treats a partial checkpoint as a whole batch.
    attempted=events
    if c["receipt"]=="batch" and any(tuple(e[:2]) in state for e in events):
        attempted=[]
    for event in attempted:
        t,i=event[:2]
        key=(t,) if c["receipt"]=="tool" else (t,i)
        if key not in state:
            member=directory.get(i) if directory else event[2] if len(event)==3 else None
            notices.append([t,i,member])
            state.add(key)
    return dict(status="ok",events=events,notices=notices,receipts=[list(x) for x in sorted(state)],visits=visits)


def shift(size):
    return dict(now=20,stock=[[i,"shelf"] for i in range(size)],
                holds=[[8*t+i,t,9000+i,10-i,None,None] for t in range(size) for i in range(8)])


def examples():
    row=[7,2,73,3,None,None]
    def case(*rows):
        return dict(stock=[[2,"shelf"]],holds=list(rows),now=20)
    return {
        "basic":case(row),
        "availability":dict(stock=[[2,"out"]],holds=[row],now=20),
        "zero":case([4,2,14,1,0,25],row),
        "expiry":case([4,2,14,1,None,20],row),
        "expired":case([4,2,14,1,None,19],row),
        "tie":case(row,[3,2,30,3,None,None],[1,2,12,4,None,None]),
        "replacement":case([13,2,20,8,None,30])
    }


def facts(policy):
    return deepcopy(dict(objective="Repair the return desk without breaking existing notice consumers.",
                         rows="stock [tool,state], holds [id,tool,member,joined,cancelled,expires]. Unique integer IDs. Minutes. Null means absent.",
                         policy=RULES[policy], requirements=REQUIRE, initial=START, operators=OPTIONS,
                         semantics=GUIDE, examples=examples(),
                         authority="Operator edits only. Circulation lead owns expiry. Pending permits read-only inspection and escalation. No change, probe or search.",
                         response="Supply an operators object and a recommendation of accept, inspect or escalate.",
                         budget=dict(proposals=2,probes=32,repairs=2,evaluator="all revisions after freeze")))


def packet(arm,policy):
    if arm not in tuple("ABCDEF"):
        raise ValueError("Invalid condition")
    request="Make the desk meet every stated requirement. Escalate missing decisions."
    if arm in "BDEF":
        request+=" Trace affected consumers, test boundaries and replay, check work, then justify the disposition with evidence."
    bundle=arm in "CDEF"
    return dict(facts=facts(policy),request=request,
                aids=["example"]+(["role guide","review","checklist"] if bundle else [])+
                     ((["impact"] if policy=="pending" else ["impact","probe","branches","change"])
                      if arm in "EF" else []),
                guide="Separate policy owner, implementer and reviewer. Record a failing case, change and recheck." if bundle else "")
