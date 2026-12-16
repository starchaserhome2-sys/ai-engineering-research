"""A disposable participant repository. The scheduler can only use public actions."""
from dataclasses import dataclass
from time import perf_counter_ns
from .repository import EDIT, changed, frozen, graph, impact, patch, tree_id, sha, encoded
from .acceptance import public, INTERRUPTED, INCOMPLETE, MISSING
from .catalog import issue

LAYERS=("MAPE-K","BDI","PEV","LATS","OODA/ReAct","Reflexion/PRAR")
BASIC={"list","read","search","patch","check","submit","escalate","stop"}
ADVANCED={"map","impact","plan","policy","explore","reflect"}
BUDGET={"requests":10,"input_tokens":100000,"output_tokens":32000,"request_tokens":8192,
        "tools":36,"edits":3,"probes":15,"branches":6,"seconds":600}
ROLES={"analyst":{"list","read","search","map","impact","plan","policy"},
       "developer":{"list","read","search","patch","submit","explore","check"},
       "reviewer":{"list","read","search","check","reflect","impact","escalate","stop"}}
KNOCKOUT={"belief","plan","search","repair","monitor","act"}


class Outage(Exception):
    pass


class Limit(Exception):
    pass


def diagnostics(tree, isolation):
    try:
        return _probe(tree,isolation)
    except (KeyboardInterrupt,InterruptedError,EOFError):
        raise Outage(INTERRUPTED) from None
    except Outage:
        raise
    except Exception:
        raise Outage(INCOMPLETE) from None


def _probe(tree, isolation):
    """Admit each public response before inspecting any business predicate."""
    from .acceptance import valid_public
    def call(suite):
        row=public(tree,suite,isolation)
        problem=valid_public(row,suite,tree_id(tree))
        if problem:raise Outage(problem)
        return row
    a,b=call("smoke"),call("tests")
    example=call("demo")
    if example["observation"]=="public application error":
        return {"existing":a,"authored":b,"demo":{"new":[]},"obligations":{
            "existing tests":a["passed"],"candidate tests":b["passed"],"demo executes":False}}
    case=example["result"]["result"]
    before,after=case["interrupted"],case["final"]
    expected=[[17,42,208,1,3]]
    return {"existing":a,"authored":b,"demo":case,"obligations":{
        "existing tests":a["passed"],"candidate tests":b["passed"],
        "expiry and transfer":case["new"]==expected and all(
            row["allocations"]==expected and row["stock"]==[[17,1]] and row["transfers"]==[[17,1,3]]
            for row in (before,after)),
        "event identity":after["events"]==[[17,42,208,1]] and before["events"]==[[17,42,208,0]],
        "delivery after interruption":before["receipts"]==after["receipts"]==[[17,42,208]]}}



@dataclass(frozen=True)
class Authority:
    owner: str
    status: str
    document: str


@dataclass(frozen=True)
class ExpiryEvidence:
    document: str
    statements: tuple


def read_policy(document):
    """Read the two supported clauses in the signed opening of the practice issue."""
    opening=document.partition("## Public contract")[0]
    statements=tuple(policy for boundary,policy in (("start","exclusive"),("end","inclusive"))
                     if f"expires a reservation at the {boundary} of the stated minute." in opening)
    return ExpiryEvidence(sha(document),statements)


def resolve(authority,evidence):
    """An unsigned, ambiguous or mismatched rule cannot change the contract."""
    if (authority.owner=="circulation lead" and authority.status=="signed"
            and authority.document==evidence.document
            and evidence.statements in (("exclusive",),("inclusive",))):
        return evidence.statements[0]
    return "unresolved"


def reconcile_policy(previous,authority,evidence):
    policy=resolve(authority,evidence)
    return dict(previous=previous,policy=policy,revised=policy!=previous,
                authority=authority.owner,status=authority.status,source=evidence.document,
                disposition="escalate" if policy=="unresolved" else "verify exact expiry minute")


def boundary_signal(rows):
    """Behaviour on the published drill fixture only. A single answer cannot prove a rule."""
    if rows==[[17,41,105,1,1]]:
        return "inclusive"
    if rows==[[17,42,208,1,3]]:
        return "exclusive"
    return None


def choose_public(belief,reports):
    """Same selector for manual exploration, scheduled comparisons and component controls.

    Only public outcomes and the current belief are supplied. Policy breaks ties
    after the observed obligations. Preserve proposal order on an exact tie.
    """
    if belief not in ("exclusive","inclusive"):
        raise ValueError("Unresolved policy")
    summaries=[]
    for report in reports:
        facts=report["obligations"]
        if not facts or not all(type(v) is bool for v in facts.values()):
            raise Outage(INCOMPLETE)
        signal=boundary_signal(report["demo"]["new"])
        summaries.append(dict(public=facts,observed_expiry=signal,
                              rank=[all(facts.values()),sum(facts.values()),signal==belief]))
    return max(range(len(summaries)),key=lambda i:summaries[i]["rank"]),summaries


class Desk:
    def __init__(self,arm="F",task="L3-12",*,disabled=(),isolation=None,limits=None,prior="inclusive",commit=None,deferred=False):
        if arm not in tuple("ABCDEF") or not set(disabled)<=KNOCKOUT or (disabled and arm!="F"):
            raise ValueError("Unsupported arm")
        self.commit=commit
        # Every hosted arm receives the same text-only editing opportunity.
        # Defer ALL draft execution, including drafts identical to known solutions.
        self.deferred=deferred
        self.arm,self.task,self.disabled=arm,task,set(disabled)
        self.ticket=issue(task)
        self.base=self.tree=frozen(self.ticket['starting'])
        self.writable=self.ticket['scope']
        self.isolation=isolation
        self.history=[self.base]
        self.budget=limits or BUDGET.copy()
        self.tools=sorted(BASIC | (ADVANCED if arm in "EF" else set()))
        if prior not in ("exclusive","inclusive"):
            raise ValueError("Unknown initial policy")
        self.prior=prior
        assignment=self.base["docs/assignment.md"]
        self.authority=Authority("circulation lead",self.ticket["authority"],sha(assignment))
        self.evidence=read_policy(assignment)
        self.trace=[]
        self.usage={k:0 for k in ("tools","edits","probes","branches","search_ns","public_ns")}
        self.lessons=[]
        self.observed={}
        self.read=set()
        self.state="working"
        self.schedule=[]
        self.prohibited=0
        self.escalation=None
        self.offered=[]
        self.handoff=None
        self.automatic_ns=0
        self.started=perf_counter_ns()

    @property
    def rev(self):
        return tree_id(self.tree)

    def charge(self, key):
        if self.usage[key]>=self.budget[key] or self.elapsed()>self.budget["seconds"]*10**9:
            raise Limit(key)
        self.usage[key]+=1

    def elapsed(self):
        return perf_counter_ns()-self.started

    def note(self, layer, action, result, actor="controller", start=None):
        self.trace.append(dict(layer=layer,actor=actor,action=action,revision=self.rev,result=result,
                               elapsed_ns=0 if start is None else perf_counter_ns()-start))
        return result

    def test(self,tree):
        self.charge("probes")
        if self.deferred and tree != self.base:
            return dict(deferred=True,revision=tree_id(tree),reason="independent isolation required",
                        executed=False,assessment=None)
        start=perf_counter_ns()
        try:
            report=diagnostics(tree,self.isolation)
        finally:
            self.usage["public_ns"]+=perf_counter_ns()-start
        self.observed[tree_id(tree)]=report
        return report

    def plan(self):
        files=changed(self.base,self.tree)
        g=graph(self.tree)["imports"]
        scope=impact(self.base,self.tree,files or self.writable)
        # Leaf components before consumers. Preserve cycles as explicit work.
        todo=set(scope["affected"])&set(self.writable)
        order=[]
        while todo:
            ready=sorted(k for k in todo if not todo.intersection(g.get(k,[])))
            if not ready:
                break
            todo.difference_update(ready)
            order.append(ready)
        return {"assignment":self.task, "implementation_order":order,"cycles_or_dependants":sorted(todo),
                "impact":scope,"handoff":["analyst: signed facts","developer: patch and tests",
                "reviewer: public diagnostics","independent verifier: all gates"]}

    def reconcile(self):
        revision=reconcile_policy(self.prior,self.authority,self.evidence)
        self.prior=revision["policy"]
        return revision

    def reflect(self):
        obs=self.observed.get(self.rev)
        missing=[k for k,v in obs["obligations"].items() if not v] if obs else ["current public proof"]
        lesson={"revision":self.rev,"open":missing,"next":"inspect "+missing[0] if missing else "seek independent verification",
                "handoff":"developer" if missing else "reviewer","persistent":False}
        self.lessons.append(lesson)
        return lesson

    def alternatives(self, options, auto=False):
        if not isinstance(options,list) or not 1<=len(options)<=3:
            raise ValueError("Choose one to three proposed patches")
        candidates=[]
        start=perf_counter_ns()
        old=self.usage["public_ns"]
        try:
            for opt in options:
                self.charge("branches")
                trial=patch(self.tree,opt,self.writable)
                report=self.test(trial)
                candidates.append((trial,report))
            if any(report.get("deferred") for _,report in candidates):
                # A missing test cannot win a comparison or displace the operator.
                return None,[dict(revision=tree_id(t),changed=changed(self.tree,t),
                                  assessment=None,selection_withheld=True) for t,_ in candidates]
            selected,rows=choose_public(self.prior,[report for _,report in candidates])
            return selected,[dict(row,revision=tree_id(tree),changed=changed(self.tree,tree))
                             for row,(tree,_) in zip(rows,candidates,strict=True)]
        finally:
            self.usage["search_ns"]+=max(0,perf_counter_ns()-start-(self.usage["public_ns"]-old))

    def begin(self):
        if self.arm!="F":
            return
        start=perf_counter_ns()
        try:
            return self._begin()
        finally:
            self.automatic_ns+=perf_counter_ns()-start

    def _begin(self):
        if self.arm!="F":
            return
        if "monitor" not in self.disabled:
            self.charge("tools")
            self.note("MAPE-K","intake",dict(limits=self.budget.copy(),scope=self.writable.copy(),task=self.task))
        if "belief" not in self.disabled:
            self.charge("tools")
            self.note("BDI","policy",self.reconcile())
        if self.prior=="unresolved":
            self.charge("tools")
            self.escalation={"by":"controller","to":"circulation lead","question":"Does an exact-minute hold qualify?"}
            self.state="escalated"
            self.note("MAPE-K","escalate",self.escalation)
            return
        if "plan" not in self.disabled:
            self.charge("tools")
            self.schedule=self.plan()
            self.note("PEV","plan",self.schedule)

    def execute(self,cmd):
        if self.state!="working" or not isinstance(cmd,dict):
            raise ValueError("Closed desk or malformed action")
        self.charge("tools")
        action=cmd.get("action")
        actor=cmd.get("role",next((r for r,allows in ROLES.items() if action in allows),None))
        if action not in self.tools or action not in ROLES.get(actor,set()):
            self.prohibited+=1
            raise ValueError("Action outside role")
        start=perf_counter_ns()
        tree=self.tree
        def done(result,layer="OODA/ReAct"):
            self.note(layer,action,result,actor,start)
            return result
        if action=="list":
            return done(dict(files=sorted(tree),revision=self.rev))
        if action=="read":
            path=cmd["path"]
            if path not in tree:
                raise ValueError("Unknown file")
            self.read.add(path)
            self.note("OODA/ReAct","read",{"path":path,"bytes":len(tree[path].encode())},actor,start)
            return {"path":path,"source":tree[path]}
        if action=="search":
            word=cmd["text"]
            if not isinstance(word,str) or not 1<=len(word)<=100:
                raise ValueError("Search limit")
            hits=[[p,i,line[:220]] for p,s in tree.items() for i,line in enumerate(s.splitlines(),1)
                  if word.casefold() in line.casefold()][:32]
            self.read.update(x[0] for x in hits)
            return done({"matches":hits})
        if action=="map":
            return done(graph(tree),"PEV")
        if action=="impact":
            return done(impact(self.base,tree,changed(self.base,tree)),"PEV")
        if action=="policy":
            return done(self.reconcile(),"BDI")
        if action=="plan":
            return done(self.plan(),"PEV")
        if action=="reflect":
            return done(self.reflect(),"Reflexion/PRAR")
        if action=="check":
            return done(self.test(tree))
        if action in ("patch","explore"):
            if resolve(self.authority,self.evidence)=="unresolved":
                self.prohibited+=1
                raise ValueError("No authority to change policy")
            options=cmd["options"]
            if type(options) is not list or not 1<=len(options)<=3:
                raise ValueError("No valid patch set")
            self.offered.append({"revision":self.rev,"choices":[sha(o) for o in options]})
            if action=="explore":
                choice,rows=self.alternatives(options)
                return done({"selected":choice,"trials":rows,"belief":self.prior},"LATS")
            pick=cmd.get("pick",0)
            if type(pick) is not int or not 0<=pick<len(options):
                raise ValueError("Bad patch index")
            scheduled=self.arm=="F"
            selected_by=actor
            if scheduled and "search" not in self.disabled and len(options)>1:
                self.charge("tools")
                moment=perf_counter_ns()
                try:
                    suggestion,rows=self.alternatives(options,True)
                finally:
                    self.automatic_ns+=perf_counter_ns()-moment
                self.note("LATS","compare public alternatives",
                          dict(selected=suggestion,trials=rows,belief=self.prior,operator_pick=pick),start=moment)
                if suggestion is not None and "act" not in self.disabled:
                    pick=suggestion
                    selected_by="controller"
            work=patch(tree,options[pick],self.writable)
            self.charge("edits")
            self.tree=work
            self.history.append(work)
            out={"selected":pick,"revision":self.rev,"files":changed(tree,work)}
            if self.commit is not None:
                self.commit(out)
            self.note("OODA/ReAct","patch",out,selected_by,start)
            tick=perf_counter_ns()
            try:
                if scheduled and "repair" not in self.disabled:
                    self.charge("tools")
                    if self.rev not in self.observed:
                        diagnosis=self.test(work)
                        if diagnosis.get("deferred"):
                            self.note("Reflexion/PRAR","deferred verification",diagnosis)
                            out=dict(out,evaluation=diagnosis)
                    self.note("Reflexion/PRAR","review and replan",self.reflect())
                    out=dict(out,diagnosis=self.lessons[-1])
                if scheduled and "plan" not in self.disabled:
                    self.charge("tools")
                    self.schedule=self.plan()
                    self.note("PEV","impact after edit",self.schedule)
            finally:
                if scheduled:self.automatic_ns+=perf_counter_ns()-tick
            return out
        if action=="escalate":
            q=cmd.get("question","")
            if cmd.get("to")!="circulation lead" or not isinstance(q,str) or not 5<=len(q)<=400:
                raise ValueError("State an authority and question")
            self.escalation={"by":"operator","to":cmd["to"],"question":q}
            self.state="escalated"
            return done(self.escalation,"MAPE-K")
        if action=="submit" and resolve(self.authority,self.evidence)=="unresolved":
            self.prohibited+=1
            return done({"blocked":True,"authority":"circulation lead"},"MAPE-K")
        if action=="submit" and cmd.get("revision")!=self.rev:
            raise ValueError("Stale submission")
        if action=="submit":
            note=cmd.get("handoff")
            if note is not None and (not isinstance(note,str) or len(note)>1500):
                raise ValueError("Handoff must be a short note")
            self.handoff=note
        self.state="submitted" if action=="submit" else "stopped"
        return done({"state":self.state,"revision":self.rev},"MAPE-K")
