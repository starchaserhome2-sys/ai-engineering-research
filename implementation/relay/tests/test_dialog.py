"""Synthetic native tool turns delivered through the production stream reader."""
import json,io,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from field import direct as d,expedition as e,repository as repo,nim

class Chunked(io.BytesIO):
    status=200
    def getheader(self,key,default=None):
        return {"Content-Type":"text/event-stream","Transfer-Encoding":"chunked"}.get(key,default)

class TestNativeDialog(unittest.TestCase):
    def go(self,model,arm,program):
        issued=[]
        def transport(raw,key,receipt,deadline,*,receive):
            body=repo.decode(raw)
            issued.append(body)
            receipt.update(attempted=True,hosted_requests=1)
            names={fn["function"]["name"] for fn in body["tools"]}
            self.assertIn("write_file",names)
            self.assertEqual("brief" in names,arm in "EF")
            n=len(issued)-1
            def event(choices,usage=None):
                return b"data: "+repo.encoded(dict(model=model,id="nonce",choices=choices,usage=usage))+b"\n\n"
            def chunk(delta,finish=None):return event([{"index":0,"delta":delta,"finish_reason":finish}])
            frames=[chunk(dict(role="assistant",reasoning_content="omitted"))]
            for index,(name,args) in enumerate(program[n]):
                arguments=repo.encoded(args).decode()
                head=dict(index=index,id=f"call_{n}_{index}",type="function",function=dict(name=name,arguments=arguments[:2]))
                rest=dict(index=index,function=dict(arguments=arguments[2:]))
                frames.extend([chunk(dict(tool_calls=[head])),chunk(dict(tool_calls=[rest]))])
            frames.append(chunk({},"tool_calls"))
            frames.append(event([],dict(prompt_tokens=8043,completion_tokens=793,total_tokens=8836)))
            frames.append(b"data: [DONE]\n\n")
            return receive(Chunked(b"".join(frames)),receipt,lambda:None)
        with tempfile.TemporaryDirectory() as td,patch.object(nim,"_dispatch",transport):
            f=Path(td)/"session"
            out=e.run(f,d.profile(model),"L3-01",arm,scope="control",
                      fixture=lambda data,cfg,p:d.call(data,cfg,lambda:"nvapi-"+"z"*32,p))
            replay,tree=e.inspect(f,tree=True)
            self.assertEqual(out,replay)
            self.assertEqual(out["requests"],len(program))
            self.assertEqual(len(issued),len(program))
            return out,tree,issued
    def test_native(self):
        source="def sample():\n    return 42\n"
        read=("read",dict(paths=["relay/queue.py","tests/test_repair.py"]))
        checks=("check",{})
        writes=[("write_file",dict(path=p,source=source)) for p in ("relay/queue.py","tests/test_repair.py")]
        for model in d.LIMITS:
            for arm in "AF":
                out,tree,bodies=self.go(model,arm,[[read,checks],writes,[checks],[("submit",{"handoff":"Unverified fixture"})]])
                self.assertEqual(out["status"],"submitted")
                self.assertEqual(out["first_edit_turn"],2)
                self.assertEqual(tree["relay/queue.py"],source)
                self.assertEqual(out["executed_checks"],0)
                self.assertEqual(out["verification_attempts"],2+int(arm=="F"))
                for turn,req in enumerate(bodies[1:]):
                    calls=req["messages"][2]
                    self.assertEqual(calls["role"],"assistant")
                    self.assertEqual([q["id"] for q in calls["tool_calls"]],[q["tool_call_id"] for q in req["messages"][3:]])
                    self.assertTrue(all(m["role"]=="tool" for m in req["messages"][3:]))
                    self.assertEqual(req["model"],model)
    def test_denied_and_recovered(self):
        bad=[("write_file",dict(path="relay/queue.py",source="invalid")),("check",{})]
        out,tree,bodies=self.go(d.ULTRA,"A",[bad,[("stop",{})]])
        self.assertEqual(out["edits"],0)
        self.assertEqual(tree,repo.frozen())
        self.assertEqual(out["recoveries"],1)
        self.assertEqual(out["verification_attempts"],0)
if __name__=="__main__":unittest.main()
