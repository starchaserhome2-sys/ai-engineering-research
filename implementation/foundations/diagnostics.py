"""Study 02 public diagnostic observations. No hidden fixtures or provider access."""
import json
from . import auth, grading, router, worker
from .bundle import digest, encoded, REVIEW
from .tasks import packet

PROTOCOL = "diagnostic/1.0.0"
AVAILABLE = {"available", "candidate_error"}
OBSERVATIONS = {
    "not_requested": "unassessed",
    "available": "diagnostic available",
    "candidate_error": "candidate feedback",
    "invalid_tool_arguments": "verified failure",
    "unavailable": "evaluation unavailable",
    "incomplete": "evaluation incomplete",
    "interrupted": "interrupted evaluation",
    "unverified": "unverified evidence",
}
OUTAGES = {
    **{code:"unavailable" for code in worker.INFRA_ERRORS},
    "local_evaluation_failure":"unavailable",
    "incomplete_worker_response":"incomplete",
    "invalid_worker_response":"unverified",
    "invalid_diagnostic_transport":"unverified",
    "inconsistent_diagnostic_evidence":"unverified",
    "diagnostic_interrupted":"interrupted",
}


def signal(category, reason=None, steps=None):
    return dict(protocol=PROTOCOL, classification=category, reason=reason, steps=steps,
                available=(None if category in ("invalid_tool_arguments","not_requested")
                           else category in AVAILABLE))


def failure(reason):
    return signal(OUTAGES[reason],reason)


def permitted(arm, name, sql):
    return (arm in ("A","B","C","D") and (name=="example" or name=="review" and arm in ("C","D"))
            and type(sql) is str and bool(sql.strip()) and len(sql.encode())<=worker.SQL_BYTES)


def descriptor(proposal, arm, turn):
    """Preserve a bounded diagnostic request even if the evaluator never responds."""
    if not proposal or proposal["action"] not in ("example","review"):
        return None
    name = proposal["action"]
    sql = proposal.get("sql")
    reason = None
    if turn!=1:
        reason = "repair budget exhausted"
    elif set(proposal)!={"action","sql"}:
        reason = "unexpected diagnostic field"
    elif not permitted(arm,name,sql):
        reason = "tool declined"
    return dict(turn=turn, tool=name, rejected=reason, proposal_digest=digest(proposal),
                query=sql if type(sql) is str and len(sql.encode())<=worker.SQL_BYTES else None)


def _present(task, arm, name, sql, calibration, state, public):
    data = dict(candidate=digest(sql), diagnostic=state, public_example=public,
                context=digest([PROTOCOL,task,arm,name,calibration,sql]))
    if name=="review":
        data.update(checklist=REVIEW,scope="Only the displayed case was run.",
                    handoff="Return a correction or an unresolved policy decision to the responsible role.")
    return data


def _visible(info, result):
    expected = grading._oracle(info["task"],info["visible"])
    difference = grading._difference(expected,info["columns"],result)
    return dict(ok=result["ok"], columns=result["columns"], rows=result["rows"], expected=expected,
                passed=not difference, detail=difference or "Visible rows match.", error=result["error"])


def _unavailable(reason):
    return dict(ok=False, columns=[], rows=[], expected=None, passed=None, detail="No valid observation.",
                error=reason)


def evaluate(task, arm, name, sql, calibration=False):
    if not permitted(arm,name,sql):
        raise ValueError("Invalid tool, arguments or condition.")
    def stop(code):
        return _present(task,arm,name,sql,calibration,failure(code),_unavailable(code))
    try:
        info = packet(task,calibration)
        batch = worker.execute(task,sql,[info["visible"]])
        if type(batch) is not list or len(batch)!=1 or type(batch[0]) is not dict:
            return stop("incomplete_worker_response")
        row = batch[0]
        if not worker._error(None).keys() <= row.keys():
            return stop("incomplete_worker_response")
        if not worker._valid_result(row,1):
            return stop("invalid_worker_response")
        reason = row["error"]
        if reason in worker.INFRA_ERRORS:
            return stop(reason)
        visible = _visible(info,row)
        category = "candidate_error" if reason or not visible["passed"] else "available"
        state = signal(category,reason or (None if visible["passed"] else "example_mismatch"),row["steps"])
        return _present(task,arm,name,sql,calibration,state,visible)
    except TimeoutError:
        return stop("timeout")
    except (InterruptedError, EOFError):
        return stop("diagnostic_interrupted")
    except Exception:
        # Never echo an exception or ask the model to fix the apparatus.
        return stop("local_evaluation_failure")


def _validated_public(data,task,arm,request,calibration):
    """Independently check the worker result semantics and the request binding."""
    state = data["diagnostic"]
    reason = state["reason"]
    visible = data["public_example"]
    if reason in OUTAGES:
        expected = failure(reason)
        exposed = _unavailable(reason)
    else:
        error = visible["error"]
        row = dict(ok=visible["ok"],rows=visible["rows"],columns=visible["columns"],
                   steps=state["steps"],error=error,samples_ns=[] if error else [0])
        if not worker._valid_result(row,1) or error in worker.INFRA_ERRORS:
            raise ValueError("Invalid public result.")
        exposed = _visible(packet(task,calibration),row)
        code = error or (None if exposed["passed"] else "example_mismatch")
        expected = signal("candidate_error" if code else "available",code,row["steps"])
    canonical = _present(task,arm,request["tool"],request["query"],calibration,expected,exposed)
    if encoded(data)!=encoded(canonical):
        raise ValueError("Diagnostic evidence mismatch.")
    return expected


def validate(feedback,task,arm,request,calibration):
    if (type(feedback) is not dict or set(feedback)!={"id","jsonrpc","result"}
            or type(feedback["id"]) is not int or feedback["id"]!=1 or feedback["jsonrpc"]!="2.0"):
        raise ValueError("Invalid transport.")
    result = feedback["result"]
    if (type(result) is not dict or set(result)!={"content","isError"}
            or type(result["content"]) is not list or len(result["content"])!=1):
        raise ValueError("Invalid diagnostic envelope.")
    content = result["content"][0]
    if (type(content) is not dict or set(content)!={"type","text"} or content["type"]!="text"
            or type(content["text"]) is not str or len(content["text"].encode()) > 131072
            or auth.contains_secret(content["text"])):
        raise ValueError("Invalid diagnostic content.")
    data = json.loads(content["text"],object_pairs_hook=router._unique)
    state = _validated_public(data,task,arm,request,calibration)
    if (content["text"]!=encoded(data).decode() or
            result["isError"] is not (state["available"] is False)):
        raise ValueError("Diagnostic transport contradicts observed state.")
    return state


def perform(request,task,arm,calibration,rpc):
    if request["rejected"]:
        return signal("invalid_tool_arguments",request["rejected"]),None
    call = dict(jsonrpc="2.0",id=1,method="tools/call",
                params=dict(name=request["tool"],arguments=dict(sql=request["query"])))
    try:
        feedback = rpc(call,task,arm,calibration)
    except (KeyboardInterrupt, InterruptedError, EOFError):
        return failure("diagnostic_interrupted"),None
    except TimeoutError:
        return failure("timeout"),None
    except Exception:
        return failure("local_evaluation_failure"),None
    try:
        return validate(feedback,task,arm,request,calibration),feedback
    except (KeyboardInterrupt, InterruptedError, EOFError):
        return failure("diagnostic_interrupted"),None
    except Exception:
        # Untrusted/malformed transport text never reaches a provider or a receipt.
        return failure("invalid_diagnostic_transport"),None


def _state(state,requested=True,consistent=True):
    category=state["classification"]
    return dict(state, requested=requested, consistent=consistent, observation=OBSERVATIONS[category],
                eligible=consistent and (category in AVAILABLE or
                                         category in ("not_requested","invalid_tool_arguments")))


def inconsistent():
    return _state(failure("inconsistent_diagnostic_evidence"),consistent=False)


def _recorded(r):
    if r["kind"]!="live":
        return _state(signal("not_requested"),False)
    if r.get("diagnostic_protocol")!=PROTOCOL:
        return inconsistent()
    events=r["events"]
    requested=[]
    observed=[]
    for i,event in enumerate(events):
        if event["action"]=="response":
            request=event["diagnostic_request"]
            if request is not None:
                if (request["turn"]!=event["turn"]
                        or request["proposal_digest"]!=event["proposal_digest"]):
                    return inconsistent()
                requested.append((i,request))
            elif event["turn"]==1 and r["requests"]>1:
                return inconsistent()
        elif event["action"]=="diagnostic":
            observed.append((i,event))
    if len(requested)!=len(observed):
        if r["status"]=="interrupted" and len(requested)==len(observed)+1:
            return _state(failure("diagnostic_interrupted"))
        return inconsistent()
    if not requested:
        if r["requests"]>1 or str(r.get("failure")).startswith("diagnostic: "):
            return inconsistent()
        return _state(signal("not_requested"),False)
    last=None
    for turn,((start,request),(end,item)) in enumerate(zip(requested,observed),1):
        if (turn>2 or request["turn"]!=turn or end!=start+1 or item["turn"]!=turn
                or (end+1<len(events) and events[end+1]["action"]!="reserved")
                or request["tool"]!=item["tool"] or request["query"]!=item["query"]
                or item["selected_by"]!="model" or item["request_digest"]!=digest(request)
                or item["transport"]!="in-process JSON-RPC"
                or item["feedback_digest"]!=digest(item["feedback"])):
            return inconsistent()
        state=item["diagnostic"]
        if request["rejected"]:
            if (request["rejected"] not in ("tool declined","unexpected diagnostic field","repair budget exhausted")
                    or (turn==2)!=(request["rejected"]=="repair budget exhausted")
                    or item["feedback"] is not None or r["status"]!="failed"
                    or r["failure"]!=request["rejected"] or r["submission"] is not None):
                return inconsistent()
            actual=signal("invalid_tool_arguments",request["rejected"])
        else:
            expected=descriptor(dict(action=request["tool"],sql=request["query"]),r["arm"],turn)
            if expected is None or expected["rejected"] or expected!=request:
                return inconsistent()
            if item["feedback"] is None:
                actual=failure(state["reason"])
            else:
                actual=validate(item["feedback"],r["task"],r["arm"],request,r["seed"]==1801)
        if encoded(actual)!=encoded(state):
            return inconsistent()
        if not state["available"]:
            if end!=len(events)-1 or r["requests"]!=turn or r["outcome"] is not None:
                return inconsistent()
            if state["available"] is False:
                status="interrupted" if state["classification"]=="interrupted" else "unavailable"
                reason="operator interrupt" if status=="interrupted" else "diagnostic: "+state["reason"]
                recovered=(r["status"]=="interrupted"
                           and r["failure"]=="Recovered after interruption. No retry.")
                if (not recovered and (r["status"]!=status or r["failure"]!=reason)) or r["submission"] is not None:
                    return inconsistent()
        last=state
    if last["available"] and r["status"] in ("accepted","rejected") and r["requests"]!=2:
        return inconsistent()
    return _state(last)


def recorded(r):
    try:
        state=_recorded(r)
        return dict(state,requests=max(
            sum(e.get("diagnostic_request") is not None for e in r.get("events",[])),
            sum(e.get("action")=="diagnostic" for e in r.get("events",[]))))
    except Exception:
        return dict(inconsistent(),requests=None)


def replay(r):
    """Validate successful historical observations again on visible data only.

    A recorded outage remains excluded. A new local run cannot restore its counterfactual.
    """
    state=recorded(r)
    if not state["eligible"]:
        return state
    for event in r["events"]:
        if event["action"]!="diagnostic" or not event["diagnostic"]["available"]:
            continue
        fresh=evaluate(r["task"],r["arm"],event["tool"],event["query"],r["seed"]==1801)
        if not fresh["diagnostic"]["available"]:
            return _state(fresh["diagnostic"])
        saved=json.loads(event["feedback"]["result"]["content"][0]["text"])
        # An observed answer can replay across SQLite builds with different instruction counts.
        if encoded(fresh["public_example"])!=encoded(saved["public_example"]):
            return inconsistent()
    return state
