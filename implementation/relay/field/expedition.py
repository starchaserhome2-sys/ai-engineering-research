"""One session interpreter. Live, controlled participants, read-only replay and safe continuation."""
from datetime import datetime,timezone
from pathlib import Path
import re,secrets,time
from . import direct, catalog, nim
from .studio import Studio,VERSION as interface, unavailable,public_report
from .dialogue import parse, Context
from .journal import Tape,Footprints,Incomplete
from .repository import sha,tree_id,encoded,decode,changed,engine
from .nim_connect import now, require, digest

VERSION="relay-session/2.6.1"
QUESTION="Does added engineering guidance, tooling or orchestration change delivery and resource use?"
def header(cfg,*,scope,assignment,arm,phase,plan,slot,utc,trial,purpose,nonce):
    direct.validate(cfg)
    require(datetime.fromisoformat(utc).tzinfo and re.fullmatch("[0-9a-f]{32}",trial))
    require(scope in ("reviewer","control","commission-08") and re.fullmatch("[a-z0-9-]+",slot))
    if scope=="commission-08":
        require(cfg==direct.profile(cfg["model"]) and cfg["model"] in direct.LIMITS and re.fullmatch("[0-9a-f]{64}",plan))
    else:require(plan is None and phase==scope)
    if purpose=="engineering":
        case=catalog.issue(assignment)
        require(arm in tuple("ABCDEF") and nonce is None)
        require(phase in ("principal","calibration","repeat","reviewer","control"))
    else:
        direct.synthetic(purpose,nonce)
        require(assignment is arm is None and phase in ("diagnostic","control","reviewer"))
        case={}
    return dict(scope=scope,assignment=assignment,arm=arm,phase=phase,plan=plan,id=slot,utc=utc,trial=trial,
                purpose=purpose,nonce=nonce,configuration=cfg,model=cfg["model"],engine=engine(),version=VERSION,
                provider="NVIDIA NIM",url=nim.URL,interface=interface,question=QUESTION if case else "Interface compatibility",
                starting_revision=case.get("revision"),task_hash=sha(case),billing="free developer trial only",
                inference_ceiling=None,retries=False)
def confirm(h):
    keys=("scope","assignment","arm","phase","plan","utc","trial","purpose","nonce")
    require(encoded(h)==encoded(header(h["configuration"],slot=h["id"],**{k:h[k] for k in keys})))

class Clock:
    def __init__(self,tape):
        self.log=tape
        self.elapsed=0
        self.last=time.perf_counter_ns()
    def mark(self,name):
        step=time.perf_counter_ns()
        value=self.log.sample("clock",lambda:dict(stage=name,elapsed_ns=self.elapsed+step-self.last))
        require(value["stage"]==name and type(value["elapsed_ns"]) is int and value["elapsed_ns"]>=self.elapsed)
        self.elapsed=value["elapsed_ns"]
        self.last=step
        return self.elapsed/1e6

def evaluate(log,verify,stats,tree):
    rev=tree_id(tree)
    log.add("check-start",dict(revision=rev))
    def one():
        if verify is None:return unavailable(rev)
        try:return public_report(rev,verify(dict(tree)))
        except (EOFError,TimeoutError,OSError,InterruptedError):return unavailable(rev,"check interrupted")
    report=log.sample("public",one)
    require(report==public_report(rev,report))
    stats["verification_attempts"]+=1
    stats["executed_checks"]+=int(report["executed"])
    stats["failed_checks"]+=int(report["passed"] is False)
    if report["passed"] and stats["first_probe_success"] is None:
        stats["first_probe_success"]=stats["interactions"]
    return report

def post(log,raw,h,dispatch,stats):
    cfg=h["configuration"]
    log.add("reservation",dict(model=h["model"],bytes=len(raw),digest=digest(raw),ordinal=log.reservations+1,
                                retry=False,purpose=h["purpose"]))
    row=log.sample("reply",lambda:dispatch(raw,cfg,h["purpose"]))
    rec=direct.validate_reply(row,raw,cfg,h["purpose"])
    if h["scope"]!="control" and decode(raw)["stream"] and rec["result"]=="ok":
        require(rec["stream_events"] and rec["first_delta_ms"] is not None and rec["first_delta_ms"]<=rec["latency_ms"])
    stats["interactions"]+=1
    stats["requests"]+=rec["hosted_requests"]
    stats["http_status"]=rec["http_status"]
    stats["resume_after_utc"]=rec["resume_after_utc"]
    stats["category"]=rec["category"]
    if rec["attempted"]:
        stats["request_bytes"]+=len(raw)
        stats["latency_ms"]+=rec["latency_ms"] or 0
        if stats["wire_identity"] is None:stats["wire_identity"]=rec["returned_model"]
        stats["identity_complete"]&=(direct.observed(h["model"],rec["returned_model"]) and
                                      stats["wire_identity"]==rec["returned_model"])
        u=rec["usage"]
        if u is not None:
            stats["known_input_tokens"]+=u["prompt_tokens"]
            stats["known_output_tokens"]+=u["completion_tokens"]
            stats["metered_requests"]+=1
            if u["reasoning_tokens"] is not None:
                stats["known_reasoning_tokens"]+=u["reasoning_tokens"]
                stats["reasoning_reports"]+=1
    return row["text"],rec

def counts():
    fields="""requests interactions metered_requests reasoning_reports known_input_tokens known_output_tokens
    known_reasoning_tokens request_bytes invalid_actions recoveries edits proposals reversals tools controller_tools
    verification_attempts executed_checks failed_checks repair_cycles nonprogress_interventions controller_bytes
    exploration redundant source_bytes fresh_source_bytes context_evictions"""
    return dict(dict.fromkeys(fields.split(),0),identity_complete=True,wire_identity=None,http_status=None,resume_after_utc=None,
                category=None,controller_names=[],controller_ms=0.,tool_ms=0.,latency_ms=0.,
                first_probe_success=None,first_edit_turn=None,first_edit_ms=None,first_check_turn=None,first_check_ms=None,
                submit_turn=None,input_before_first_edit=None,source_before_first_edit=None)

def events(log,desk,stats,turn,outcome):
    rows=desk.events[:]
    desk.events.clear()
    measured=[row.pop("elapsed_ns") for row in rows]
    costs=log.sample("costs",lambda:dict(ns=measured))["ns"]
    require(len(costs)==len(rows) and all(type(x) is int and x>=0 for x in costs))
    for event,ns in zip(rows,costs):
        key=event["action"]
        stats["tool_ms"]+=ns/1e6
        if event["actor"]=="controller":
            stats["controller_tools"]+=1
            if key not in stats["controller_names"]:stats["controller_names"].append(key)
            stats["controller_ms"]+=ns/1e6
            stats["controller_bytes"]+=event["context_bytes"]
        else:stats["tools"]+=1
        stats["exploration"]+=int(key in ("list","search","read","brief","diff","impact","explore"))
        stats["source_bytes"]+=event.get("source_bytes",0)
        stats["fresh_source_bytes"]+=event.get("new_source_bytes",0)
        stats["redundant"]+=int(event.get("redundant",False))
    log.add("events",dict(turn=turn,events=rows,revision=desk.revision,feedback=sha(outcome)))

def conclude(log,clock,h,stats,status,reason,desk=None,ctx=None):
    elapsed=clock.mark("finish")
    n=stats["requests"]
    valid=bool(n) and stats["metered_requests"]==n
    revision=desk.revision if desk else None
    submitted=revision if status=="submitted" else None
    mods=changed(desk.original.tree,desk.tree) if desk else []
    require(engine()==h["engine"])
    out=dict(**h,**stats,status=status,reason=reason,last_revision=revision,submitted_revision=submitted,
             modified=mods,returned_model=stats["wire_identity"] if n and stats["identity_complete"] else None,
             duration_ms=elapsed,usage_complete=valid,
             input_tokens=stats["known_input_tokens"] if valid else None,
             output_tokens=stats["known_output_tokens"] if valid else None,
             total_tokens=stats["known_input_tokens"]+stats["known_output_tokens"] if valid else None,
             reasoning_tokens=stats["known_reasoning_tokens"] if n and stats["reasoning_reports"]==n else None,
             compacted_steps=ctx.omitted if ctx else 0,escalation_actor=("controller" if not n else "participant")
             if status=="escalated" else None,handoff_sha256=sha(desk.handoff) if submitted else None,
             gates=None,acceptance=None,human_interventions=[],parent=log.seal)
    return log.finish(out),desk.tree if desk else None

def execute(log,h,dispatch,verify,progress=None,stop=None):
    confirm(h)
    log.add("assignment",h)
    clock=Clock(log)
    cfg=h["configuration"]
    stats=counts()
    if h["purpose"]!="engineering":
        purpose=h["purpose"]
        raw=direct.body(cfg,direct.synthetic(purpose,h["nonce"]),purpose)
        text,rec=post(log,raw,h,dispatch,stats)
        exact=False
        if rec["result"]=="ok":
            if purpose in ("stream","probe"):exact=text==h["nonce"]
            else:
                try:exact=decode(text)==dict(code=h["nonce"]) and (purpose!="tool" or rec["native_tool"])
                except (ValueError,TypeError,RecursionError,OverflowError):pass
        return conclude(log,clock,h,stats,"verified" if exact else "incomplete",
                        "exact challenge" if exact else rec["result"] if text is None else "challenge mismatch")
    desk=Studio(h["assignment"],h["arm"],verify=lambda tree:evaluate(log,verify,stats,tree))
    opening=desk.opening()
    events(log,desk,stats,0,opening)
    ctx=Context(opening)
    clock.mark("intake")
    status=reason=None
    recovering=failed=False
    with Footprints() as memory:
        memory.seen(["revision",desk.revision])
        while not desk.terminal:
            # At a safe boundary only, a local pause leaves an exactly replayable open prefix.
            if stop and log.n==log.size and stop():raise Incomplete("paused at boundary")
            try:raw,evicted=ctx.prepare(desk,cfg)
            except (ValueError,TypeError,OverflowError,UnicodeError,RecursionError):
                status,reason="unavailable","context or protected data"
                break
            stats["context_evictions"]+=evicted
            text,rec=post(log,raw,h,dispatch,stats)
            turn=stats["interactions"]
            if rec["result"]=="ok" and not stats["identity_complete"]:
                status,reason="incomplete","identity drift"
                break
            if rec["result"]!="ok":
                status="stopped" if rec["result"]=="refusal" else "incomplete"
                reason=rec["result"]
                break
            before=desk.tree
            acquired=stats["source_bytes"]
            calls=None
            try:
                if rec["native_tool"]:
                    from . import native
                    envelope=decode(text)
                    calls=envelope["calls"]
                    action=native.decode_calls(calls,desk.revision,desk.tools)
                else:action=parse(text,desk.revision)
            except ValueError as error:
                action={"action":"invalid"}
                result=dict(ok=False,error_code="format",error=str(error),revision=desk.revision,
                            valid_headers=sum(1 for line in text.splitlines() if line=="END_WRITE" or line.startswith("WRITE ")))
            else:
                if action["action"]=="patch":stats["proposals"]+=1
                if action["action"]=="inspection":
                    # One or more whole-file READ lines plus a single final CHECK. Admission
                    # of every path precedes delivery or execution. No mutating action can join.
                    result=desk.act(dict(action="read",paths=action["paths"]))
                    if result["ok"]:
                        checked=desk.act(dict(action="check"))
                        require(checked["ok"] and checked["revision"]==result["revision"]==desk.revision)
                        result["check"]=checked["check"]
                        result["review"]={k:v for k,v in checked.items() if k in ("reflect","intervention")}
                else:result=desk.act(action)
            name=action["action"] if action["action"] in desk.tools or action["action"]=="inspection" else "invalid"
            events(log,desk,stats,turn,result)
            delta=changed(before,desk.tree)
            ms=clock.mark("step")
            if result["ok"]:
                if recovering:stats["recoveries"]+=1
                recovering=False
            else:
                stats["invalid_actions"]+=1
                recovering=True
            if delta:
                stats["edits"]+=1
                stats["reversals"]+=int(result.get("reversed",False) or memory.seen(["prior edit",desk.revision]))
                if failed:stats["repair_cycles"]+=1
                failed=False
                if stats["first_edit_turn"] is None and result.get("substantive"):
                    stats.update(first_edit_turn=turn,first_edit_ms=ms,source_before_first_edit=acquired,
                                 input_before_first_edit=stats["known_input_tokens"])
            check=result.get("check") or {}
            if check.get("passed") is False:failed=True
            if (stats["first_check_turn"] is None and check.get("passed") is True
                and check.get("revision")==desk.revision!=h["starting_revision"] and stats["first_edit_turn"] is not None):
                stats.update(first_check_turn=turn,first_check_ms=ms)
            if desk.terminal=="submitted":stats["submit_turn"]=turn
            if desk.terminal:warn=halt=repeated=False
            else:repeated,warn,halt=memory.progress(desk.revision,action,result,result.get("error_code"))
            coach=None
            if warn:
                stats["nonprogress_interventions"]+=1
                coach=("No new engineering evidence. Correct the action using its error, change approach, "
                       "retrieve new relevant material, edit, verify or conclude. Remaining in this cycle ends the session.")
            log.add("step",dict(turn=turn,action=name,ok=result["ok"],revision=desk.revision,
                                changed=delta,repeated=repeated,warning=warn,halt=halt,coach=coach))
            if progress and log.mode=="new":
                progress(dict(turn=turn,action=name,ok=result["ok"],edits=stats["edits"],changed=delta,
                              ran=stats["executed_checks"],controller=stats["controller_tools"],state=desk.terminal))
            if halt:
                status,reason="stalled","no progress after intervention"
                break
            ctx.update(name,result,desk.revision,delta,coach,desk.tree,text)
            if calls and name!="invalid" and result["ok"] and all(
                    type(k.get("id")) is str and re.fullmatch(r"[A-Za-z0-9._:-]{1,256}",k["id"]) for k in calls):
                ctx.previous_calls=calls
    if desk.terminal:
        status=desk.terminal
        reason={"submitted":"awaiting independent assessment","stopped":"participant stopped",
                "escalated":"controller escalation" if not stats["interactions"] else "participant escalation"}[status]
    return conclude(log,clock,h,stats,status,reason,desk,ctx)

def run(folder,cfg,assignment=None,arm=None,*,purpose="engineering",scope="reviewer",phase=None,
        slot="private",plan=None,credential=None,fixture=None,verify=None,progress=None,stop=None):
    require((scope=="control")==bool(fixture))
    h=header(cfg,scope=scope,assignment=assignment,arm=arm,phase=phase or scope,plan=plan,slot=slot,
             utc=now(),trial=secrets.token_hex(16),purpose=purpose,
             nonce=None if purpose=="engineering" else "BL-"+secrets.token_hex(8))
    tx=fixture or (lambda raw,config,kind:direct.call(raw,config,credential or nim.hidden_key,kind))
    return execute(Tape(folder,"new"),h,tx,verify,progress,stop)[0]

def inspect(folder,*,tree=False):
    tape=None
    try:
        tape=Tape(folder)
        h=tape.existing("assignment")
        out,source=execute(tape,h,None,None)
        return (out,source) if tree else out
    except Exception as exc:
        if tree:raise
        usable=(isinstance(exc,Incomplete) and tape is not None and tape.n>0 and tape.n==tape.size
                and tape.last not in ("reservation","check-start","outcome"))
        return dict(intact=False,status="interrupted" if usable else "unverified",resumable=usable,
                    reservations=tape.reservations if tape else None,receipts=tape.receipts if tape else None,
                    rows=tape.n if tape else None,evidence=tape.seal if tape else None,
                    reason="verified prefix" if usable else "inconsistent or uncertain delivery",acceptance=None)

def resume(folder,pin,*,scope="reviewer",credential=None,fixture=None,verify=None,progress=None,stop=None):
    pre=inspect(folder)
    require(pre.get("resumable") and pin==pre["evidence"] and (scope=="control")==bool(fixture))
    tape=Tape(folder,"continue",pin)
    h=tape.existing("assignment")
    require(h["scope"]==scope and h["purpose"]=="engineering")
    tx=fixture or (lambda raw,config,kind:direct.call(raw,config,credential or nim.hidden_key,kind))
    return execute(tape,h,tx,verify,progress,stop)[0]
