"""Offline controls for the same session caller, journal, serializer and parser used by the operator."""
import json, tempfile, unittest, shutil
from pathlib import Path
from unittest.mock import patch
from field import direct as d, expedition as e, nim, dialogue, journal, repository as repo
from field.nim_connect import digest

class Player:
    """Only temporary, synthetic test messages. No credential can reach a socket."""
    def __init__(self,actions):
        self.actions=iter(actions)
        self.calls=0
    def __call__(self,raw,cfg,kind):
        def fake(data,token,rec,deadline,*,receive):
            self.calls+=1
            self.last=repo.decode(raw)
            script=next(self.actions)
            out=script(self.last) if callable(script) else script
            rec.update(attempted=True,hosted_requests=1,http_status=200)
            if isinstance(out,int):
                class Rate:
                    status=out
                    def getheader(self,k,default=None):return "120" if k=="Retry-After" else default
                    def read(self,n):return b"rate limit" if out==429 else b"insufficient credits"
                return receive(Rate(),rec)
            text=json.dumps(out) if type(out) is dict else out
            usage=dict(prompt_tokens=6030,completion_tokens=266,total_tokens=6296,reasoning_tokens=30)
            payload=repo.encoded(dict(model=cfg["model"],usage=usage,choices=[dict(finish_reason="stop",index=0,
              message=dict(role="assistant",content=text,reasoning_content="omitted internal channel"))]))
            rec.update(response_bytes=len(payload),response_sha256=digest(payload))
            return payload
        with patch.object(nim,"_dispatch",fake):
            return d.call(raw,cfg,lambda:"nvapi-"+"v"*32,kind)

def submit(body):
    return dict(action="submit",revision=json.loads(body["messages"][-1]["content"])["revision"],handoff="Controlled exercise")
def raw_write(text):
    return "WRITE relay/queue.py\n"+text.rstrip("\n")+"\nEND_WRITE"
def issue(row):
    rev=repo.tree_id(row)
    success="corrected = True" in row["relay/queue.py"]
    return dict(revision=rev,executed=True,passed=success,checks=dict(smoke=True,tests=success),reason="public checks only")
class SessionTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir=Path(folder.name)/"run"
        self.cfg=d.profile(d.SUPER)
    def execute(self,actions,arm="A",task="L3-01",**kw):
        self.model=Player(actions)
        out=e.run(self.dir,self.cfg,task,arm,scope="control",fixture=self.model,**kw)
        self.assertEqual(out,e.inspect(self.dir,tree=True)[0])
        self.assertEqual(self.model.calls,out["requests"])
        return out
    def test_extended_lifecycle(self):
        series=[{"action":"read","paths":["relay/queue.py","tests/test_repair.py"]}]
        # Investigate a long sequence of distinct real source slices.
        start=repo.frozen()
        for p in ["relay/storage.py","relay/service.py","relay/notifications.py","tests/test_smoke.py"]:
            lines=start[p].splitlines()
            series.extend(dict(action="read",path=p,start=i+1,end=i+1) for i,line in enumerate(lines) if line.strip())
        series+=['{"action":"search","text":"invalid\\q"}',dict(action="read",path="relay/queue.py",symbol="choose")]
        series+=[raw_write(start["relay/queue.py"]+"\nround_id = "+str(i)) for i in range(5)]
        series.extend([dict(action="check"),raw_write(start["relay/queue.py"]+"\ncorrected = True"),
                       dict(action="check"),submit])
        out=self.execute(series,verify=issue)
        self.assertGreater(out["requests"],128)
        self.assertGreater(out["rows"],1000)
        for key,value in dict(edits=6,invalid_actions=1,recoveries=1,executed_checks=2,failed_checks=1,repair_cycles=1,
                               status="submitted",acceptance=None,gates=None).items():self.assertEqual(out[key],value,key)
        self.assertEqual(out["total_tokens"],len(series)*6296)
        self.assertGreater(out["input_tokens"],100000)
        self.assertGreater(out["output_tokens"],32000)
        self.assertEqual(out["first_check_turn"],len(series)-1)
        self.assertGreater(out["compacted_steps"],0)
        self.assertIn("## Public contract",self.model.last["messages"][0]["content"])
        self.assertNotIn("omitted internal channel",str(self.model.last))
        print("Long session control", {k:out[k] for k in ("rows","requests","tools","edits","recoveries","total_tokens","compacted_steps","first_check_turn","submit_turn","status")})
    def test_protocol_recovery_and_repeated_nonprogress(self):
        out=self.execute(['bad json','bad json','bad json'])
        self.assertEqual(out["status"],"stalled")
        self.assertTrue(out["nonprogress_interventions"])
    def test_new_evidence_breaks_nonprogress_cycle(self):
        with journal.Footprints() as history:
            patch={"action":"patch"}
            style={"ok":True,"substantive":False}
            self.assertEqual(history.progress("v1",patch,style,None)[1:],(True,False))
            self.assertEqual(history.progress("v1",{"action":"read"},{"ok":True,"sources":{"ticket":"discovery"}},None)[1:],(False,False))
            self.assertEqual(history.progress("v2",patch,style,None)[1:],(True,False))
            self.assertTrue(history.progress("v3",patch,style,None)[2])
        with journal.Footprints() as history:
            redundant={"ok":True,"redundant":True}
            self.assertEqual(history.progress("v",{"action":"read"},redundant,None)[1:],(True,False))
            self.assertTrue(history.progress("v",{"action":"read"},redundant,None)[2])
    def test_unexecuted_probe_cannot_clear_cosmetic_warning(self):
        start=repo.frozen()["relay/queue.py"]
        out=self.execute([raw_write(start+"\n# earlier"),dict(action="check"),raw_write(start+"\n# later"),dict(action="stop")])
        self.assertEqual((out["status"],out["requests"],out["executed_checks"]),("stalled",3,0))
    def test_repeated_no_effect(self):
        out=self.execute([dict(action="list")]*8)
        self.assertEqual(out["status"],"stalled")
        self.assertLess(out["requests"],8)
    def test_no_repeat_after_uncertain(self):
        self.execute([dict(action="stop")])
        for f in list(self.dir.iterdir()):
            if int(f.stem)>4:f.unlink()
        prefix=e.inspect(self.dir)
        self.assertEqual(prefix["reservations"],1)
        self.assertFalse(prefix["resumable"])
        with self.assertRaises(ValueError):e.resume(self.dir,prefix["evidence"],scope="control",fixture=Player([]))
    def test_pause_and_resume(self):
        model=Player([dict(action="list"),dict(action="stop")])
        with self.assertRaises(journal.Incomplete):
            e.run(self.dir,self.cfg,"L3-01","B",scope="control",fixture=model,stop=lambda:model.calls==1)
        status=e.inspect(self.dir)
        self.assertTrue(status["resumable"])
        with self.assertRaises(ValueError):e.resume(self.dir,"0"*64,scope="control",fixture=model)
        final=e.resume(self.dir,status["evidence"],scope="control",fixture=model)
        self.assertEqual(final,e.inspect(self.dir))
        self.assertEqual(model.calls,2)
        self.assertEqual(final["status"],"stopped")
        with self.assertRaises(ValueError):e.resume(self.dir,final["evidence"],scope="control",fixture=model)
    def test_bad_tail(self):
        self.execute([dict(action="stop")])
        f=self.dir/"00000004.json"
        f.write_bytes(f.read_bytes()+b"0")
        self.assertFalse(e.inspect(self.dir)["intact"])
    def test_limit_and_credit(self):
        for http,kind in ((429,"rate"),(402,"entitlement")):
            self.dir=self.dir.parent/str(http)
            out=self.execute([http])
            self.assertIsNone(out["total_tokens"])
            self.assertEqual(out["reason"],kind)
            self.assertEqual(out["requests"],1)
            self.assertTrue(out["resume_after_utc"])
    def test_all_openings(self):
        base=self.dir
        for i in range(1,13):
            task="L3-%02d"%i
            revisions=set()
            for arm in "ABCDEF":
                self.dir=base/(task+arm)
                out=self.execute([{"action":"stop"}],arm,task)
                revisions.add(out["starting_revision"])
                if (task,arm)==("L3-10","F"):
                    self.assertEqual(out["escalation_actor"],"controller")
                    self.assertEqual(out["requests"],0)
                else:self.assertEqual(out["requests"],1)
            self.assertEqual(len(revisions),1)
    def test_auto_edit_only_current(self):
        source=repo.frozen()["relay/queue.py"]
        new=source.replace("matches = []","matches = list()")
        out=self.execute([raw_write(new),submit],"F")
        self.assertIn("check",out["controller_names"])
        self.assertEqual(out["executed_checks"],0)
        self.assertNotIn("matches = []",str(self.model.last))
        self.assertEqual(out["status"],"submitted")
    def test_large_payloads_and_other_model(self):
        raw=d.body(self.cfg,[{"role":"user","content":"x"*75000}])
        self.assertGreater(repo.decode(raw)["max_tokens"],8192)
        raw=d.body(d.profile(d.ULTRA),[{"role":"user","content":"x"*300000}])
        self.assertEqual(repo.decode(raw)["max_tokens"],32768)
        with self.assertRaises(ValueError):d.profile(d.SUPER,completion=131073)
        self.cfg=d.profile("example/compatible",context=98304,completion=20000)
        self.assertEqual(self.execute([dict(action="stop")])["status"],"stopped")
    def test_secret_echo(self):
        out=self.execute(["nvapi-"+"v"*32])
        self.assertEqual(out["reason"],"sensitive")
        self.assertFalse(any(b"v"*30 in p.read_bytes() for p in self.dir.iterdir()))
    def test_echo_and_no_scope_confusion(self):
        def echo(x):return x["messages"][0]["content"].split()[-1]
        for model in d.LIMITS:
            run=self.dir/model
            out=e.run(run,d.profile(model),purpose="probe",scope="control",fixture=Player([echo]))
            self.assertEqual(out["status"],"verified")
            self.assertEqual(e.inspect(run),out)
        with self.assertRaises(ValueError):
            e.run(self.dir,self.cfg,"L3-01","A",scope="commission-08",fixture=Player([]))
    def test_raw_ambiguity(self):
        with self.assertRaises(ValueError):dialogue.parse('{"action":"stop","action":"submit"}',"x")
        with self.assertRaises(ValueError):dialogue.parse("WRITE relay/queue.py\ncode","x")
        with self.assertRaises(ValueError):dialogue.parse(raw_write("x")+"\nprose","x")
        out=self.execute(["WRITE ../x\nabc\nEND_WRITE",dict(action="stop")])
        self.assertFalse(out["edits"])
if __name__=="__main__":unittest.main()
