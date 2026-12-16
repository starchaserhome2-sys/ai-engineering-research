"""NIM SSE controls. The HTTP socket is replaced. Never load a credential."""
import json,io,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from field import direct as d,expedition as e,repository as r,nim,stream_reader

class Frames(io.BytesIO):
    status=200
    def getheader(self,key,default=None):
        return "text/event-stream; charset=utf-8" if key=="Content-Type" else default

def sequence(model,answer):
    def event(content):return b"data: "+r.encoded(content)+b"\r\n\r\n"
    def frame(delta,end=None):return event(dict(model=model,choices=[dict(delta=delta,index=0,finish_reason=end)]))
    return [b":keep-alive\n\n",frame(dict(role="assistant",reasoning_content="never in transcript")),
            frame(dict(content=answer[:3])),frame(dict(content=answer[3:])),frame({},"stop"),
            event(dict(model=model,choices=[],usage=dict(prompt_tokens=30,completion_tokens=25,total_tokens=55,
                                            completion_tokens_details=dict(reasoning_tokens=7)))),b"data: [DONE]\n\n"]

class Events(unittest.TestCase):
    def play(self,model,change=lambda sequence:sequence):
        def dispatch(raw,key,receipt,deadline,*,receive):
            req=r.decode(raw)
            self.assertEqual(req["model"],model)
            self.assertTrue(req["stream"] and req["stream_options"]["include_usage"])
            nonce=req["messages"][0]["content"].split()[-1]
            receipt.update(attempted=True,hosted_requests=1)
            return receive(Frames(b"".join(change(sequence(model,nonce)))),receipt,lambda:None)
        with tempfile.TemporaryDirectory() as td,patch.object(nim,"_dispatch",dispatch):
            folder=Path(td)/"tape"
            out=e.run(folder,d.profile(model),scope="control",purpose="stream",
                      fixture=lambda raw,cfg,kind:d.call(raw,cfg,lambda:"nvapi-"+"s"*32,kind))
            self.assertEqual(out,e.inspect(folder,tree=True)[0])
            self.assertFalse(any(b"never in transcript" in f.read_bytes() for f in folder.glob("*")))
            self.assertEqual(out["requests"],1)
            return out
    def test_full(self):
        for model in d.LIMITS:
            out=self.play(model)
            self.assertEqual(out["status"],"verified")
            self.assertEqual(out["reasoning_tokens"],7)
    def test_drop(self):
        self.assertEqual(self.play(d.ULTRA,lambda rows:rows[:-1])["reason"],"uncertain")
    def test_missing_usage(self):
        self.assertEqual(self.play(d.ULTRA,lambda rows:rows[:-2]+rows[-1:])["reason"],"accounting")
    def test_mixed_model(self):
        self.assertEqual(self.play(d.SUPER,lambda rows:rows[:2]+sequence(d.ULTRA,"other")[2:])["reason"],"identity")
    def test_embedded_key(self):
        self.assertEqual(self.play(d.SUPER,lambda _:sequence(d.SUPER,"nvapi-"+"s"*32))["reason"],"sensitive")
    def test_read_syntax(self):
        from field.dialogue import parse
        self.assertEqual(parse("READ a b\nREAD c","r")["paths"],["a","b","c"])
        self.assertEqual(parse("READ a b\n\nREAD c\nCHECK","r"),{"action":"inspection","paths":["a","b","c"]})
        for bad in ("READ a\nSTOP","SUBMIT result\nCHECK","ESCALATE\nWRITE a","WRITE a\nabc\nEND_WRITE\nCHECK"):
            with self.assertRaises(ValueError):parse(bad,"r")
if __name__=="__main__":unittest.main()
