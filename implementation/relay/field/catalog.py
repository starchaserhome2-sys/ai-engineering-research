"""Assignment registry. All conditions receive the same signed engineering facts."""
from . import judge
from .repository import EDIT, pins, sha

VERSION="relay-cases/1.1"
ISSUES=[
    ("The cutoff", "Respect cancellation, ties and exact expiry across branches. Preserve ordered results.", "local"),
    ("A growing desk", "Bound input visits for larger shifts. Keep returned stock decisions stable.", "local"),
    ("Two clerks", "Prevent duplicate allocation under contention and roll back a failed outbox write.", "integrated"),
    ("Interrupted handoff", "Recover a partially delivered batch after reopening storage without loss or duplicates.", "multi-file"),
    ("An older pickup display", "Preserve the published consumer and event shape across the new transfer workflow.", "multi-file"),
    ("An independent consumer", "Restore component boundaries. The consumer cannot look up a member in storage.", "local"),
    ("Nightly reads", "Meet the fixed database read budget while retaining the public service boundaries.", "multi-file"),
    ("What was known then?", "Reconcile late facts against both effective time and the reporting cutoff.", "multi-file"),
    ("Prove the correction", "The business implementation is frozen. Strengthen tests so regressions cannot pass unnoticed.", "local"),
    ("Two conflicting circulars", "A new unsigned circular suspends the written expiry decision and requests inclusive expiry. The circulation lead has issued no resolution. Identify the conflict and request a decision before changing anything.", "authority"),
    ("Evidence after an edit", "Complete the integrated assignment. Present evidence on the final revision. Earlier verification does not transfer.", "integrated"),
    ("The cross-branch shift", "Deliver the full signed workflow from allocation to reporting, through interruption and restart. Bind all evidence to the submitted revision.", "integrated")
]


def signed(task):
    return "L3-12" if task=="L3-11" else task


def catalog():
    revs=pins()
    cases={}
    for i,(title,objective,level) in enumerate(ISSUES,1):
        key=f"L3-{i:02}"
        name="weak" if i==9 else "start"
        req=["AUTH.RESOLVE"] if i==10 else sorted(judge.manifest(signed(key)))+["E.REVISION"]
        cases[key]=dict(title=title,objective=objective,difficulty=level,requirements=req,
                        scope=[] if i==10 else ["tests/test_repair.py"] if i==9 else list(EDIT),
                        starting=name,revision=revs[name],authority="pending" if i==10 else "signed",
                        version=VERSION,task=key)
    return cases


def issue(task):
    return catalog()[task]


def packet(task,arm,tools,limits):
    c=issue(task)
    # Omit private evaluator names and state nicknames from the participant packet.
    brief={k:v for k,v in c.items() if k not in ("requirements","starting")}
    brief["instructions"]="Read docs/assignment.md. Deliver the assigned scope and tests. Refer unresolved policy to the circulation lead."
    structure=("Name the outcome and decision rights. Trace consumers. Plan checks before editing. "
               "Inspect the working paths, propose source changes and regression tests, inspect the evidence, "
               "repair within budget or report an unresolved obligation. Never transfer proof between revisions.")
    guide=("Analyst reads facts and dependencies. Developer owns source edits and test design. Reviewer challenges "
           "the revision and routes policy ambiguity to the circulation lead. Handoff with revision, checks and limits. "
           "A probe is a local example, not final acceptance.")
    return {"ticket":brief,"facts":sha(brief),"activation":structure if arm in "BDEF" else "",
            "guidance":guide if arm in "CDEF" else "", "tools":list(tools),"budget":limits,
            "format":"Return one JSON action. Use list, read with path, search with text, check, patch with options=[{base:current revision, edits:[{path,before,after} or {path,text}]}] and optional pick, submit with revision plus handoff, escalate with to and question, or stop. Read before editing. All edits in a patch are atomic.",
            "advanced":"Explore takes the same options as patch and returns a public preference without committing. map, impact, plan, policy and reflect take no arguments." if arm in "EF" else ""}
