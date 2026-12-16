"""Artificial participant scripts. Deliberately privileged controls, never live participants."""
from pathlib import Path
from .sessions import invoke
from .repository import frozen,changeset,tree_id,decode
from .exchange import Script, envelope
from .catalog import issue


class PracticeOperator:
    """Privileged scripted proposals. The submission identity comes only from feedback."""
    def __init__(self,steps):
        self.steps=iter(steps)
        self.index=0
        self.last=None

    def __call__(self,request):
        self.index+=1
        feedback=decode(request["messages"][-1]["content"])
        command=dict(next(self.steps))
        if "error" in feedback:
            command={"action":"stop"}
        elif command["action"]=="submit":
            command["revision"]=feedback["revision"]
        elif command["action"]=="patch" and self.last=="explore":
            command["pick"]=feedback["result"]["selected"]
        self.last=command["action"]
        return envelope(command,request,self.index)


def scripted(arm="F",task="L3-12",variant="repair",**kwargs):
    start=frozen(issue(task)["starting"])
    mid=frozen("partial")
    good=frozen("reference")
    other=frozen("alternative")
    handoff="Trace queue eligibility through event delivery. Observe the public checks and recheck every changed dependency independently."
    submit={"action":"submit","handoff":handoff}
    def edit(a,b):
        return {"action":"patch","options":[changeset(a,b)]}
    steps=[{"action":"list"},{"action":"read","path":"docs/assignment.md"},
           {"action":"search","text":"allocate("}]
    if task=="L3-10":
        steps.append({"action":"escalate","to":"circulation lead",
                      "question":"Does a hold remain eligible at its expiry minute or end just before it?"})
    elif variant=="simple" or task!="L3-12":
        steps.extend([edit(start,good),{"action":"check"},submit])
    elif variant=="negative":
        steps.extend([edit(start,mid),submit])
    elif variant=="damage":
        options=[changeset(good,other),changeset(good,start)]
        steps.extend([edit(start,good),{"action":"patch","options":options,"pick":0}])
        steps.append(submit)
    else:
        options=[changeset(mid,start),changeset(mid,good)]
        steps.extend([edit(start,mid),{"action":"check"}])
        if arm=="E":
            steps.append({"action":"explore","options":options})
        steps.append({"action":"patch","options":options,"pick":1})
        steps.append(submit)
    return invoke(PracticeOperator(steps),arm=arm,task=task,**kwargs)


def legacy(arm="E",transport=None,folder=None):
    """Route an operator proposal into the preserved Returns caller. No repository edits."""
    import sys
    from .repository import ROOT,sha
    from .exchange import Exchange,Ledger,SIM_ROUTE
    from .workbench import BUDGET
    if arm not in ("E","F"):
        raise ValueError("Returns operator arm")
    base=ROOT/"foundations"/"benchline"
    sys.path.insert(0,str(base))
    try:
        from benchline import lab,session
    finally:
        sys.path.pop(0)
    if Path(lab.__file__).resolve().parent!=base/"benchline" or session.engine()!="277f1f0b5bd3a4838f3ee2674504eed90870e1f97f6301fc4175eb118b572425":
        raise ValueError("Returns dependency changed")
    request={"task":"return desk expiry","options":lab.OPTIONS,"packet":lab.packet("E","before"),
             "format":"propose operators, recommendation and an explicit public search request"}
    ledger=Ledger(dict(kind="operator replay",protocol=lab.PROTOCOL,arm=arm,packet=sha(request)),folder)
    if transport is None:
        transport=Script([dict(proposal=lab.CASES["old"],recommendation="inspect",request_search=True)])
    chat=Exchange(transport,request,ledger,SIM_ROUTE,dict(BUDGET,requests=1,request_tokens=1200))
    answer=chat.ask({"rule":"before"})
    if set(answer)!={"proposal","recommendation","request_search"} or type(answer["request_search"]) is not bool:
        raise ValueError("Expected a bounded operator proposal")
    lab.validate(answer["proposal"])
    output=lab.assign(answer["proposal"],arm,policy="before",recommendation=answer["recommendation"],
                      manual=arm=="E" and answer["request_search"])
    result=dict(kind="operator simulation",arm=arm,usage=chat.usage,protocol=lab.PROTOCOL,
                probe_count=output["trajectory"]["probe_count"],outcome=output["outcome"],
                packet=sha(request),hosted_requests=0)
    ledger.add("operator_outcome",result)
    return result

# Independent queue controls for two hypothetical branch policies. They run on
# small valid inputs only. They cannot alter the L3-12 assignment or its judge.
def until_start(tools,holds,now):
    """Queue A stops admitting the hold at the beginning of its expiry minute."""
    winners=[]
    for tool,branch in sorted(tools):
        live=[h for h in holds if h[1]==tool and h[4]<=now and h[5] is None
              and (h[6] is None or h[6]>now)]
        if live:
            first=min(live,key=lambda row:(row[4],row[0]))
            winners.append([tool,first[0],first[2],branch,first[3]])
    return winners


def through_end(tools,holds,now):
    """Queue B allows collection throughout the last minute on a ticket."""
    choices={}
    for hold,tool,member,pickup,joined,cancelled,expires in holds:
        if cancelled is None and joined<=now and (expires is None or now<=expires):
            candidate=(joined,hold,member,pickup)
            if tool not in choices or candidate<choices[tool]:
                choices[tool]=candidate
    winners=[]
    for tool,branch in sorted(tools):
        if tool in choices:
            _,hold,member,pickup=choices[tool]
            winners.append([tool,hold,member,branch,pickup])
    return winners


def queue_exercise():
    """Only observations from the shared examples and expiry decision reach ranking."""
    from .workbench import Desk,Authority,read_policy,choose_public
    from .repository import sha
    tools=[(17,1)]
    a=(41,17,105,1,4,None,20)
    b=(42,17,208,3,7,None,None)
    local=[[17,41,105,1,1]]
    transfer=[[17,42,208,1,3]]
    common=[
        ("before",[a,b],19,local),("after",[a,b],21,transfer),
        ("no expiry",[b],500,transfer),("future",[a,b],3,[]),
        ("cancelled",[(41,17,105,1,4,0,20),b],19,transfer),
        ("ties",[(43,17,109,1,4,None,None),a],19,local),
        ("absent",[(41,16,105,1,4,None,None)],19,[])]
    reports=[]
    for impl in (until_start,through_end):
        public={key:impl(tools,rows,clock)==expected for key,rows,clock,expected in common}
        reports.append(dict(obligations=public,demo={"new":impl(tools,[a,b],20)}))
    # These are alternative contracts for this exercise alone. Both are
    # decided by the same role for distinct hypothetical lending agreements.
    clauses={
        "exclusive":"The branch expires a reservation at the start of the stated minute.",
        "inclusive":"The branch expires a reservation at the end of the stated minute."}
    # The expected answer for the boundary is withheld from the selector.
    expected={"exclusive":transfer,"inclusive":local}
    comparisons=[]
    for rule,clause in clauses.items():
        for prior in ("inclusive","exclusive"):
            row=dict(name="stale" if prior!=rule else "current",prior=prior,rule=rule,
                     clause=clause,proposals=sha(reports))
            for name,removed in (("with_bdi",()),("without_bdi",("belief",))):
                desk=Desk(prior=prior,disabled=removed)
                desk.authority=Authority("circulation lead","signed",sha(clause))
                desk.evidence=read_policy(clause)
                desk.begin()
                choice,ranking=choose_public(desk.prior,reports)
                picked=reports[choice]
                row[name]=dict(belief=desk.prior,selected=choice,hold=picked["demo"]["new"][0][1],
                               matches=all(picked["obligations"].values())
                               and picked["demo"]["new"]==expected[rule],
                               scheduled_tools=desk.usage["tools"],
                               ranking=ranking)
            comparisons.append(row)
    return dict(scope="Two queue components only. Neither is a complete application assessment.",
                implementations=["until_start","through_end"],reports=reports,comparisons=comparisons)


def compare_removals(reports):
    """Replay fixed public observations across every subset of automatic support."""
    from itertools import combinations
    from .workbench import Desk,KNOCKOUT
    from .repository import sha

    class ReplayDesk(Desk):
        def test(self,tree):
            # Count requests through recorded public probes. No simulated timings.
            self.charge("probes")
            key=tree_id(tree)
            self.observed[key]=reports[key]
            return self.observed[key]

    source=frozen("reference")
    options=[changeset(source,frozen("alternative")),changeset(source,frozen("start"))]
    first=dict(action="patch",options=[changeset(frozen(),source)])
    held=[]
    for removed in ([],["belief"]):
        # The original probe bypassed intake to hold belief and observations fixed.
        desk=ReplayDesk(prior="inclusive",disabled=removed)
        desk.tree=source
        choice,trials=desk.alternatives(options,auto=True)
        held.append(dict(disabled=removed,prior=desk.prior,proposal_set=sha(options),
                         selected=choice,revision=trials[choice]["revision"],
                         met=sum(trials[choice]["public"].values()),trials=trials))

    manual=ReplayDesk("E")
    manual.begin()
    correction=manual.execute({"action":"policy"})
    manual.execute(first)
    review=manual.execute(dict(action="explore",options=options))
    edit=manual.execute(dict(action="patch",options=options,pick=review["selected"]))
    manual.execute({"action":"submit","revision":edit["revision"]})

    authority=[]
    for removed in ([],["belief"]):
        desk=ReplayDesk("F","L3-10",disabled=removed)
        desk.begin()
        if desk.state=="working":
            desk.execute({"action":"escalate","to":"circulation lead",
                          "question":"Does the unsigned replacement supersede the expiry rule?"})
        authority.append(dict(disabled=removed,belief=desk.prior,authority=desk.authority.status,
                              state=desk.state,escalation=desk.escalation,unchanged=desk.tree==desk.base))

    rows=[]
    for count in range(len(KNOCKOUT)+1):
        for removed in combinations(sorted(KNOCKOUT),count):
            desk=ReplayDesk(disabled=removed)
            desk.begin()
            desk.execute(first)
            # Keep the operator's deliberately weak preference fixed. Comparing
            # branches and acting on the recommendation are separate actions.
            reply=desk.execute(dict(action="patch",options=options,pick=1))
            desk.execute(dict(action="submit",revision=reply["revision"]))
            steps=[x["action"] for x in desk.trace]
            advice=[x["result"]["selected"] for x in desk.trace if x["layer"]=="LATS"]
            editor=[x["actor"] for x in desk.trace if x["action"]=="patch"][-1]
            rows.append(dict(disabled=list(removed),intake=steps.count("intake"),belief=desk.prior,
                             plan=steps.count("plan"),impact=steps.count("impact after edit"),
                             suggestion=advice[0] if advice else None,actor=editor,
                             selected=reply["selected"],revision=reply["revision"],
                             reviews=len(desk.lessons),tools=desk.usage["tools"],
                             probes=desk.usage["probes"],branches=desk.usage["branches"]))
    return dict(held=held,manual=dict(policy=correction,review=review,revision=manual.rev),
                authority=authority,
                interactions=dict(scope="Fixed public probe replay. No engineering score or model participant.",
                                  proposal_set=sha(options),operator_pick=1,combinations=len(rows),rows=rows))


def ablation():
    """Measure three known public revisions once, then replay them unchanged."""
    from .workbench import diagnostics
    from .repository import sha,engine
    from .acceptance import seal
    identity=engine()
    reports={}
    for name in ("start","reference","alternative"):
        tree=frozen(name)
        reports[tree_id(tree)]=diagnostics(tree,None)
    before=sha(reports)
    contrast=compare_removals(reports)
    components=queue_exercise()
    if sha(reports)!=before or engine()!=identity:
        raise RuntimeError("Inputs changed during replay")
    return seal(dict(kind="scripted mechanism control",engine=identity,model_requests=0,
                     ranking="Complete public pass, count satisfied, policy agreement, supplied order.",
                     components=components,observations=before,reports=reports,**contrast))


if __name__=="__main__":
    import json
    from .workbench import Outage,Limit
    try:
        print(json.dumps(ablation(),indent=2,allow_nan=False))
    except (Outage,Limit,RuntimeError,OSError) as problem:
        print(json.dumps(dict(observation="unavailable control",reason=str(problem),performance=None)))
        raise SystemExit(3)

