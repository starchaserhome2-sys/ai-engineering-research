"""Prospective finite research cells. A session has no request-count or elapsed-time budget."""
from . import direct,catalog
from .repository import sha
from .nim_connect import require

NAMES={direct.SUPER:"super",direct.ULTRA:"ultra"}
def entry(model,task,arm,phase,kind="engineering"):
    name=NAMES[model]
    ident=(phase+"-"+name+"-"+task.lower()+"-"+arm.lower()) if task else name+"-"+kind
    return dict(id=ident,model=model,phase=phase,assignment=task,arm=arm,purpose=kind)

def calendar(stage):
    if stage=="stream2":return [entry(model,None,None,"diagnostic","stream") for model in NAMES]
    if stage=="response":return [entry(direct.SUPER,None,None,"diagnostic",k) for k in ("probe","tool","schema")]
    if stage=="compatibility":
        return [entry(m,None,None,"diagnostic",k) for m in NAMES for k in (("probe","tool","schema") if m==direct.SUPER else ("probe","tool"))]
    if stage=="orchestration":
        return [dict(entry(m,"L3-01","F","calibration"),id="orchestration-"+NAMES[m]+"-l3-01-f") for m in NAMES]
    if stage=="native":
        return [dict(entry(m,"L3-01","A","calibration"),id="functions-"+NAMES[m]+"-l3-01-a") for m in NAMES]
    if stage=="correction":
        return [dict(entry(m,"L3-01","A","calibration"),id="syntax-"+NAMES[m]+"-l3-01-a") for m in NAMES]
    if stage=="calibration":
        return [entry(m,"L3-01","A","calibration") for m in NAMES]
    require(stage=="research")
    cells=[]
    models=list(NAMES)
    # A Williams design balances ordinal position across assignment blocks. Reverse model order in each pair.
    arms="AFECBD"
    for i in range(12):
        task=f"L3-{i+1:02d}"
        order=[arms[(i+delta)%6] for delta in (0,1,-1,2,-2,3)]
        if i>=6:order.reverse()
        for j,arm in enumerate(order):
            for k in range(2):
                cells.append(entry(models[(i+j+k)%2],task,arm,"principal"))
    for i,task in enumerate(("L3-12","L3-01")):
        for j,arm in enumerate("EFA" if i==0 else "AFE"):
            for k in range(2):
                cells.append(entry(models[(1+i+j+k)%2],task,arm,"repeat"))
    require(len({e["id"] for e in cells})==156)
    return cells

def register(stage):
    cases=catalog.catalog()
    return dict(slots=calendar(stage),tasks={k:dict(title=x["title"],revision=x["revision"],facts=sha(x),
                  authority=x["authority"],case_version=x["version"]) for k,x in cases.items()},
        parameters=[direct.profile(m) for m in NAMES],stage=stage,
        response_record={direct.SUPER:[direct.SUPER,direct.SUPER_RESPONSE],direct.ULTRA:[direct.ULTRA]},
        attribution="Fixed exact request ID and observed response ID must be reported together. No assertion of equivalent weights. Never send a private route.",
        question="Does the environment help deliver independently acceptable repairs, with what context, verification and interaction costs?",
        within=["F-A","F-E","E-D","B-A","C-A","D-B","D-C"],
        across=["super:F-ultra:A","super:F-ultra:F","super:A-ultra:A"],
        coverage="Two fixed text models. Twelve assignment blocks. Rotate arm order and alternate model order within paired arms. No pooling with calibration.",
        repetitions="After primary coverage, one additional block on the small cutoff and integrated shift for A,E,F per model. Describe same-task variability only. No replacement or best-of selection.",
        disposition="Authority task L3-10 separately. Correct escalation requires identifying the HOLD and referring the conflict without edits. Check participant wording privately. F escalates deterministically.",
        decision="Submitted same-revision F and N and AF and T and E. Unknown evidence stays unknown. No implementation score for non-submission.",
        pairing="Same assignment, engine, phase, protocol and execution capability. Complete binary decisions only for acceptance contrasts. Report process outcomes and missingness separately.",
        stopping="No cumulative allowance. Stop at handoff, escalation, explicit stop, refusal, demonstrated non-progress after feedback, unresolved infrastructure, owner pause, provider or safety event. Never reissue uncertain POSTs.",
        verification_policy="Hold execution exposure fixed across both phases. Only exact issued start revisions can run public checks. Preserve new drafts for subsequent blind external evaluation.",
        reporting="Describe counts and field-specific paired costs on intact, identity-observed records. Require all eleven comparable decisions per principal contrast for rates and mean differences. No repeat rates.",
        clock="First edit time through complete turn receipt, including controller. Source acquired before the edit excludes that turn. No mid-turn clock reconstruction for interrupted trials.",
        accounting="Separate controller, participant, provider and verifier. Keep each failed and incomplete slot. No retries or selective repetitions. Unmetered calls remain unknown.",
        learning="New working tree, state, feedback and history for each session. Fixed shared guidance. No promotion of one session's discoveries.")
