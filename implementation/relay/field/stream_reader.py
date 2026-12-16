"""Bounded Server-Sent Events. Only a completed, metered answer is actionable."""
from hashlib import sha256
import io,time,re
from . import nim
from .repository import decode,encoded

def require(ok,why="protocol"):
    if not ok:raise nim._Rejected(why)

def read(response,evidence,plain,heartbeat=None):
    if response.status!=200:return plain(response,evidence)
    evidence["http_status"]=200
    require(response.getheader("Content-Type","").lower().partition(";")[0].strip()=="text/event-stream")
    require(response.getheader("Content-Encoding","identity").lower()=="identity")
    length=response.getheader("Content-Length")
    transfer=response.getheader("Transfer-Encoding","").lower().strip()
    require(transfer in ("","chunked") and not (transfer and length is not None))
    require(length is None or re.fullmatch(r"[0-9]{1,12}",length))
    end=identity=usage=completion_id=None
    terminal_usage=False
    reasoning_seen=None
    total=0
    output=io.StringIO()
    calls={}
    argument_size=0
    reason=False
    digest=sha256()
    start=time.monotonic_ns()
    evidence.update(stream_events=0,first_delta_ms=None)
    # Discard reasoning as it arrives. Digest the original framed bytes, never its decoded trace.
    while True:
        line=response.readline(2**21+1)
        if not line:raise nim._Rejected("uncertain")
        require(len(line)<=2**21,"protocol")
        digest.update(line)
        total+=len(line)
        frame=line.strip()
        if not frame or frame.startswith(b":"):continue
        require(frame.startswith(b"data:"))
        data=frame[5:].strip()
        if data==b"[DONE]":
            if length is not None:
                trailing=int(length)-total
                require(0<=trailing<=1024)
                rest=response.read(trailing)
                require(len(rest)==trailing and not rest.strip())
                digest.update(rest)
                total+=trailing
            break
        obj=decode(data)
        require(type(obj) is dict and not obj.get("error"),"provider")
        if obj.get("id") is not None:
            if completion_id is None:completion_id=obj["id"]
            require(isinstance(completion_id,str) and obj["id"]==completion_id)
        model=obj.get("model")
        if model is not None:
            if identity is None:identity=model
            require(type(model) is str and model==identity,"identity")
        for target in (obj,obj.get("usage") or {}):
            require(type(target) is dict)
            require(all(target.get(k) in (None,0,0.) for k in ("cost","charge","total_cost")),"cost")
        if obj.get("usage") is not None:
            fresh=nim._usage(obj["usage"])
            require(fresh is not None,"accounting")
            if usage:
                require(all(fresh[k]>=usage[k] for k in ("prompt_tokens","completion_tokens","total_tokens")),"accounting")
            if fresh["reasoning_tokens"] is not None:
                require(reasoning_seen is None or fresh["reasoning_tokens"]>=reasoning_seen,"accounting")
                reasoning_seen=fresh["reasoning_tokens"]
            usage=fresh
            if end:terminal_usage=True
        choices=obj.get("choices",[])
        require(type(choices) is list and len(choices)<=1)
        evidence["stream_events"]+=1
        if not choices:continue
        ch=choices[0]
        require(type(ch) is dict and type(ch.get("index",0)) is int and ch.get("index",0)==0 and not ch.get("error"))
        part=ch.get("delta") if ch.get("delta") is not None else {}
        require(type(part) is dict and not part.get("error") and part.get("role") in (None,"assistant"))
        require(not part.get("refusal"),"refusal")
        require(not part.get("function_call"))
        chunks=part["tool_calls"] if part.get("tool_calls") is not None else []
        require(isinstance(chunks,list) and (not end or not chunks))
        extended=False
        for piece in chunks:
            require(isinstance(piece,dict))
            index=piece.get("index",0)
            require(type(index) is int and 0<=index<=len(calls) and piece.get("type") in (None,"function"))
            if index not in calls:calls[index]=dict(id=None,name=None,args=io.StringIO())
            current=calls[index]
            patch=piece["function"] if piece.get("function") is not None else {}
            require(isinstance(patch,dict))
            for field,value in (("id",piece.get("id")),("name",patch.get("name"))):
                if value is not None and value!="":
                    require(isinstance(value,str) and current[field] in (None,value))
                    if current[field] is None:
                        current[field]=value
                        argument_size+=len(value)
                        extended=True
            delta=patch.get("arguments")
            if delta is not None:
                require(isinstance(delta,str))
                if delta:extended=True
                current["args"].write(delta)
                argument_size+=len(delta)
            require(argument_size<=4*1024*1024)

        require(all(part.get(k) is None or type(part[k]) is str for k in ("content","reasoning_content","reasoning")))
        content=part.get("content") or ""
        thought=part.get("reasoning_content") or part.get("reasoning") or ""
        require(type(content) is str and type(thought) is str and (not end or not (content or thought)))
        if thought or content or extended:
            if heartbeat:heartbeat()
            if evidence["first_delta_ms"] is None:evidence["first_delta_ms"]=(time.monotonic_ns()-start)/1e6
        if thought:reason=True
        if content:
            output.write(content)
            require(output.tell()<=4*1024*1024)
        if ch.get("finish_reason"):
            require(end is None)
            end=ch["finish_reason"]
            if obj.get("usage") is not None:terminal_usage=True
    require(end is not None,"uncertain")
    require(terminal_usage,"accounting")
    evidence.update(response_sha256=digest.hexdigest(),response_bytes=total)
    # Reuse the same response admission, with a presence flag instead of any reasoning content.
    tools=[dict(id=c["id"],type="function",function=dict(name=c["name"],arguments=c["args"].getvalue()))
           for c in calls.values()]
    return encoded(dict(model=identity,usage=usage,choices=[dict(index=0,finish_reason=end,message=dict(
        role="assistant",content=output.getvalue(),reasoning_content=reason,tool_calls=tools))]))
