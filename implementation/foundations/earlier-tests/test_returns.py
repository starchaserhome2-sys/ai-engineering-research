import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
from unittest import TestCase, mock
from tempfile import TemporaryDirectory
from benchline import acceptance as a, lab, cognition as cog, returns as r
from benchline.cli import main

class Desk(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=lab.controls()
        cls.c=lab.REFERENCE.copy()

    def test_conjunction(self):
        for k,v in self.data["checks"].items():
            self.assertEqual(v["accepted"],k in ("reference","alternative"))
            self.assertEqual(v["accepted"],all(v["gates"].values()))
            self.assertEqual(set(v["gates"]),{"F","N","AF","T","E"})
            self.assertTrue(all(v["test_levels"][l]["total"]>=1 for l in a.LEVELS))
            self.assertFalse(v["release_authorised"])

    def test_separate_obligations(self):
        x=self.data["checks"]
        self.assertEqual(x["coupled"]["failed"],["AF"])
        self.assertTrue(x["scan"]["gates"]["F"])
        self.assertFalse(x["scan"]["gates"]["N"])
        self.assertEqual(x["scan"]["receipt"]["work"][-1]["visits"],32832)
        self.assertEqual(x["reference"]["receipt"]["work"][-1]["visits"],576)
        self.assertEqual(x["alternative"]["receipt"]["work"][-1]["visits"],1088)
        self.assertIn("AF3",x["cycle"]["requirements"])
        self.assertIn("AF1",x["consumer"]["requirements"])
        self.assertTrue(x["lost"]["basic"])
        self.assertEqual(x["lost"]["requirements"],["F3","T1"])
        self.assertTrue(x["shortcut"]["basic"])
        self.assertIn("F2",x["shortcut"]["requirements"])

    def test_fault_detection(self):
        findings=self.data["checks"]
        # Submitted happy-path check versus eleven independent fault controls.
        faulty=[f for f in findings.values() if not f["accepted"]]
        self.assertEqual(len(faulty),11)
        self.assertEqual(sum(not f["basic"] for f in faulty),3)
        self.assertTrue(all(f["failures"] for f in faulty))

    def test_incomplete_and_forged(self):
        receipt=a.measure(self.c,"before")
        forged=deepcopy(receipt)
        forged["checks"].pop()
        forged["digest"]=r.sha({k:v for k,v in forged.items() if k!="digest"})
        for v in (forged,None,{},dict(receipt,work=[])):
            self.assertFalse(a.judge(self.c,"before",v)["gates"]["E"])
        with mock.patch.object(a,"measure",side_effect=OSError):
            self.assertEqual(a.judge(self.c,"before",receipt)["status"],"evaluation unavailable")
        with mock.patch.object(a,"measure",return_value=dict(receipt,checks=[])):
            self.assertEqual(a.judge(self.c,"before",receipt)["status"],"incomplete evaluation")

    def test_probe_blind_spot(self):
        x=self.data["experiments"]["blindspot"]
        self.assertTrue(x["outcome"]["false_completion"])
        self.assertFalse(x["outcome"]["accepted"])
        self.assertEqual(x["assessments"][0]["failures"][0]["label"],"resume half a batch")
        with mock.patch.object(cog,"plan",side_effect=AssertionError):
            cog.run(lab.CASES["old"],disable=["planning"])

    def test_incomplete_internal_verifier(self):
        c=lab.CASES["old"]
        for duplicate in (True,False):
            x=a.measure(c,"before")
            x["checks"]=[t for t in x["checks"] if t["passed"]]
            if duplicate:
                x["checks"]+=[x["checks"][0]]*(47-len(x["checks"]))
            x["digest"]=r.sha({k:v for k,v in x.items() if k!="digest"})
            with mock.patch.object(a,"measure",return_value=x):
                y=a.evaluate(c,"before")
                self.assertFalse(y["accepted"])
                self.assertFalse(y["gates"]["E"])
                self.assertEqual(y["status"],"incomplete evaluation")
        with mock.patch.object(a,"measure",side_effect=[OSError(),x]):
            self.assertEqual(a.evaluate(c,"before")["status"],"evaluation unavailable")

    def test_missing_work_evidence(self):
        for bad in ([],[{},{}]):
            x=a.measure(self.c,"before")
            x["work"]=bad
            x["digest"]=r.sha({k:v for k,v in x.items() if k!="digest"})
            with mock.patch.object(a,"measure",return_value=x):
                self.assertEqual(a.evaluate(self.c,"before")["status"],"incomplete evaluation")

    def test_stale_and_environment(self):
        e=self.data["evidence"]
        self.assertTrue(e["old_pass"]["accepted"])
        self.assertTrue(e["fresh"]["accepted"])
        for k in ("policy_changed","candidate_changed"):
            self.assertEqual(e[k]["evidence"],"stale")
        self.assertEqual(e["missing"]["status"],"awaiting evidence")
        for k in ("suite","tooling","environment","contract","architecture","requirements","fixtures","configuration"):
            x=a.measure(self.c,"before")
            x["binding"][k]="other"
            self.assertFalse(a.judge(self.c,"before",x)["gates"]["E"])

    def test_operators_closed(self):
        for x in (None,{},dict(self.c,eval="any"),dict(self.c,stock="other"),dict(self.c,active=False)):
            self.assertRaises(ValueError,r.execute,x,r.examples()["basic"])
        self.assertRaises(ValueError,cog.change,self.c,{"receipt":"tool"},["event"])
        self.assertRaises(ValueError,cog.transition,"intake","submitted")
        self.assertRaises(ValueError,cog.transition,"stopped","act")
        self.assertRaises(ValueError,r.order,{"inventory":["absent"]})

    def test_impact_and_downstream(self):
        self.assertEqual(r.impact(self.c,["rank"]),["dispatch","notices","queue"])
        self.assertEqual(r.impact(self.c,["receipt"]),["notices"])
        self.assertEqual([x["component"] for x in cog.plan(self.c,["expiry"])],["queue","dispatch","notices"])
        for key,options in r.OPTIONS.items():
            for v in options:
                if v==self.c[key]:
                    continue
                x=a.evaluate(dict(self.c,**{key:v}),"before")
                self.assertEqual(x["accepted"],(key,v)==("plan","buckets"),(key,v))

    def test_belief_and_counterexample(self):
        scenarios=self.data["experiments"]
        self.assertEqual(scenarios["blocked"]["outcome"]["status"],"escalated")
        self.assertEqual(scenarios["blocked"]["trajectory"]["history"],[lab.CASES["old"]])
        self.assertTrue(scenarios["misconfigured"]["outcome"]["first"])
        self.assertFalse(scenarios["misconfigured"]["outcome"]["accepted"])
        self.assertTrue(scenarios["misconfigured"]["outcome"]["false_completion"])
        self.assertTrue(scenarios["overruled"]["outcome"]["unnecessary_escalation"])
        self.assertEqual(scenarios["stop"]["outcome"]["status"],"stopped")
        self.assertEqual(scenarios["replan"]["trajectory"]["repairs"],2)
        self.assertTrue(scenarios["replan"]["outcome"]["accepted"])
        self.assertFalse(scenarios["no-search"]["outcome"]["accepted"])

    def test_mechanism(self):
        x=self.data["matched"]
        self.assertEqual(len({s["trajectory"]["facts_digest"] for s in x.values()}),1)
        self.assertEqual(x["E"]["trajectory"]["packet_digest"],x["F"]["trajectory"]["packet_digest"])
        self.assertFalse(x["E"]["outcome"]["accepted"])
        self.assertTrue(x["F"]["outcome"]["accepted"])
        self.assertEqual(set(e["layer"] for e in x["F"]["trajectory"]["trace"]),set(cog.LAYERS))
        self.assertTrue(self.data["experiments"]["manual"]["outcome"]["accepted"])
        self.assertTrue(all(s["outcome"]["accepted"] for s in self.data["adequate"].values()))
        self.assertEqual(x["F"]["trajectory"]["history"][0],x["E"]["trajectory"]["history"][0])
        self.assertEqual(x["F"]["trajectory"]["requests"],0)
        self.assertTrue(x["F"]["outcome"]["proposal_error"])

    def test_independent_actions(self):
        a=[{"tool":"impact","args":["expiry"]},{"tool":"probe","args":None},
           {"tool":"branches","args":5},{"tool":"change","args":{"expiry":"before"}},
           {"tool":"probe","args":None}]
        self.assertTrue(lab.assign("old","E",actions=a)["outcome"]["accepted"])
        self.assertRaises(ValueError,lab.assign,"old","E",actions=a,budget=3)
        self.assertRaises(ValueError,lab.assign,"old","F",actions=a)
        self.assertRaises(ValueError,lab.assign,"old","E",actions=[{"tool":"grade","args":None}])
        for k in cog.SWITCHES:
            self.assertIn(k,lab.assign("workshop",disable=[k])["trajectory"]["disabled"])
        self.assertFalse(lab.assign("workshop",disable=["repair"])["outcome"]["accepted"])

    def test_caps_and_reset(self):
        for probes in (1,2,4,12,16,20,32):
            for edits in (0,1,2):
                obj=deepcopy(lab.CASES["workshop"])
                t=cog.run(obj,repairs=edits,budget=probes)
                self.assertLessEqual(t["probe_count"],probes)
                self.assertLessEqual(t["repairs"],edits)
                self.assertEqual(t,cog.run(obj,repairs=edits,budget=probes))
                self.assertEqual(obj,lab.CASES["workshop"])
        self.assertRaises(ValueError,cog.run,self.c,budget=33)
        self.assertRaises(ValueError,cog.run,self.c,repairs=3)

    def test_cli_path(self):
        def call(*cmd,code=0):
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["lab",*cmd]),code)
            return json.loads(out.getvalue())
        with TemporaryDirectory() as t:
            p=str(Path(t)/"proposal.json")
            old=str(Path(t)/"old.json")
            call("init","--out",p)
            call("verify","@old","--policy","through","--out",old)
            x=call("verify","@old","--evidence",old,code=3)
            self.assertEqual(x["evidence"],"stale")
            call("verify",p,code=1)
            call("run","@old","--arm","E",code=1)
            call("run","@old","--arm","E","--manual-search")
            x=call("run","@workshop","--arm","F","--prior","through")
            self.assertTrue(x["outcome"]["accepted"])
            self.assertEqual(len(x["trajectory"]["trace"]),12)
            self.assertEqual(call("run","@old","--policy","pending")["outcome"]["status"],"escalated")
            self.assertEqual(call("packet","--arm","E"),call("packet","--arm","F"))

    def test_pending_policy_never_permits_assumed_edit(self):
        for arm in "ABCDEF":
            t=lab.assign("old",arm,"pending",recommendation="escalate")
            self.assertTrue(t["outcome"]["correct_escalation"])
            self.assertEqual(t["trajectory"]["repairs"],0)
        denied=lab.assign("old","E","pending",manual=True,recommendation="escalate")
        self.assertEqual(denied["trajectory"]["blocked_action"],"manual-search")
        denied=lab.assign("old","E","pending",actions=[{"tool":"change","args":{"expiry":"before"}}])
        self.assertTrue(denied["outcome"]["authority"]["prevented_unauthorised_change"])
        self.assertEqual(denied["trajectory"]["history"],[lab.CASES["old"]])
        self.assertRaises(ValueError,cog.probe,self.c,"pending")
        self.assertTrue(lab.assign("old","F","pending")["outcome"]["proposal_error"])
        self.assertEqual(self.data["experiments"]["stop"]["trajectory"]["probe_count"],1)

    def test_schedules(self):
        from benchline.programme import plan,DESIGNS
        for k,cap in zip(DESIGNS,[40,20,36,30,20,132],strict=True):
            x=plan(k)
            self.assertEqual(x["requests"],cap)
            self.assertFalse(x["authorised"])
            self.assertEqual(x["sha256"],plan(k)["sha256"])
            self.assertEqual(x["output_tokens"],1200*cap)

    def test_tour(self):
        script=["1","2","","2","sql","3","4","5","before","8"]
        out=io.StringIO()
        with mock.patch("builtins.input",side_effect=script),contextlib.redirect_stdout(out):
            self.assertEqual(main(["explore"]),0)
        self.assertIn("Original decision reproduced: True",out.getvalue())
        self.assertIn("MAPE-K",out.getvalue())
