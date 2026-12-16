"""Tests against fixed practice assets. No network, Docker daemon or actual provider."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch as replacement
from field import repository as repo, acceptance as a, study, archive, isolation, catalog, workbench, sessions, simulation
from field.adjudication import checked_evidence
from field.exchange import Script


class Practice(unittest.TestCase):
    def setUp(self):
        self.start=repo.frozen()
        self.ref=repo.frozen("reference")

    def test_pinned_trees_and_all_real_diffs(self):
        for name in ("reference","partial","alternative","weak","inflated"):
            tree=repo.frozen(name)
            self.assertEqual(tree,repo.patch(self.start,repo.changeset(self.start,tree)))
            delta=(repo.ROOT/"patches"/("start-"+name+".diff")).read_bytes().decode()
            self.assertEqual(delta,repo.diff(self.start,tree))
        self.assertTrue(archive.replay()["matches"])

    def test_scope_confinement_and_copy(self):
        for path in ("../service.py","/etc/hosts","relay/../../x","relay/__main__.py","tests/test_smoke.py",
                     "relay/storage.py:side","field/judge.py","README.md","RELAY/QUEUE.PY","relay\\service.py"):
            with self.assertRaises(ValueError):
                repo.patch(self.start,dict(base=repo.tree_id(self.start),edits=[dict(path=path,text="data")]))
        with TemporaryDirectory() as d:
            out=Path(d)/"tree"
            repo.materialize(self.start,out)
            self.assertEqual(repo.inventory(out),self.start)
            self.assertFalse((out/"field").exists())
            with self.assertRaises(FileExistsError):
                repo.materialize(self.start,out)

    def test_atomic_hunks_stale_bases_and_map(self):
        desk=workbench.Desk("A")
        k="relay/queue.py"
        edit=dict(path=k,before="def choose(",after="def choose (")
        prop={"base":desk.rev,"edits":[edit,dict(path=k,before="absent-sentinel",after="x")]}
        with self.assertRaises(ValueError):
            desk.execute(dict(action="patch",options=[prop]))
        self.assertEqual(self.start,desk.tree)
        prop["edits"].pop()
        desk.execute(dict(action="patch",options=[prop]))
        with self.assertRaises(ValueError):
            desk.execute(dict(action="patch",options=[prop]))
        result=repo.impact(self.start,desk.tree,[k])
        self.assertIn("relay/service.py",result["affected"])

    def test_novel_source_is_never_imported_for_local_review(self):
        tree={**self.start,"relay/queue.py":"raise RuntimeError('fixture')"}
        with replacement.object(a,"_known",side_effect=AssertionError("unexpected host call")):
            self.assertIsNone(a.public(tree)["passed"])
            report=a.evaluate(tree)
        self.assertIsNone(report["correct"])
        self.assertEqual(a.MISSING,report["observation"])

    def test_runner_policy(self):
        with self.assertRaises(ValueError):
            isolation.flags("moving-tag","test")
        flags=isolation.flags("sha256:"+"0"*64,"relay-test")
        for x in ("--network=none","--read-only","--cap-drop=ALL","--runtime=runsc","--user=65534:65534",
                  "--pull=never","--memory=256m","--cpus=1","--pids-limit=32","--security-opt=no-new-privileges"):
            self.assertIn(x,flags)
        self.assertFalse(set(flags).intersection({"--privileged","-v","--mount","--env-file","--env"}))

    def test_both_signed_solutions_and_a_stale_receipt(self):
        one=a.evaluate(self.ref)
        self.assertIs(one["correct"],True,json.dumps(one,ensure_ascii=True))
        self.assertTrue(checked_evidence(one))
        second=a.evaluate(self.ref,proof=one)
        self.assertTrue(second["accepted"],json.dumps(dict(original=one,reproduction=second),ensure_ascii=True))
        stale=a.evaluate(repo.frozen("alternative"),proof=one)
        self.assertIsNone(stale["correct"])
        self.assertEqual(stale["observation"],a.UNVERIFIED)
        altered=deepcopy(one)
        altered["observations"][1]["reading"]["metrics"]["workloads"][0]["visits"]+=7
        altered.pop("seal")
        with self.assertRaises(ValueError):
            checked_evidence(a.seal(altered))

    def test_coverage_outage_and_independent_agreement(self):
        data=repo.decode((repo.ROOT/"recording.json").read_bytes())
        original=data["reports"]["reference"]["observations"][0]["reading"]
        failing=data["reports"]["start"]["observations"][0]["reading"]
        missing=deepcopy(original)
        missing["checks"].pop()
        for pair,reason in [([missing],a.INCOMPLETE),([original,failing],a.INCOMPLETE),
                            ([InterruptedError()],a.INTERRUPTED),([OSError()],a.MISSING)]:
            with replacement.object(a,"measure",side_effect=pair):
                out=a.evaluate(self.ref)
                self.assertEqual(out["observation"],reason)
                self.assertIsNone(out["correct"])
                self.assertFalse(out["accepted"] or out["eligible"])

    def test_arms_share_facts_and_expose_equal_ef_tools(self):
        packets=[]
        for arm in "ABCDEF":
            d=workbench.Desk(arm)
            packets.append(catalog.packet(d.task,arm,d.tools,d.budget))
            self.assertTrue(workbench.BASIC<=set(d.tools))
            with self.assertRaises(ValueError):
                d.execute({"action":"patch","role":"reviewer","options":[]})
        self.assertEqual(len({q["facts"] for q in packets}),1)
        self.assertEqual(packets[-1],packets[-2])
        self.assertNotEqual(packets[0],packets[1])
        self.assertEqual(len(catalog.catalog()),12)

    def test_repairs_and_escalation(self):
        e=simulation.scripted("E","L3-10")
        f=simulation.scripted("F","L3-10")
        for row in (e,f):
            self.assertIsNone(row["performance"])
            self.assertTrue(row["authority"]["operational_handoff"])
            self.assertFalse(row["modified"])
        self.assertTrue(e["authority"]["operator_handoff"])
        self.assertFalse(f["authority"]["operator_handoff"])
        other=sessions.invoke(Script([{"action":"stop"}]),arm="E",task="L3-10")
        self.assertTrue(other["authority"]["missing_handoff"])
        self.assertEqual(other["authority"]["prevented"],0)

    def test_no_false_effects(self):
        for a1,b1 in product((True,False,None),repeat=2):
            v=study.difference([(a1,b1)])
            possible=[int(x)-int(y) for x,y in product((True,False),repeat=2)
                      if (a1 is None or x==a1) and (b1 is None or y==b1)]
            self.assertEqual(v["bounds"],[min(possible),max(possible)])
            self.assertEqual(v["eligible"],int(None not in (a1,b1)))
        for x,y,ok in ((0.5,0.5,True),(0.6,0.4,True),(0.5,0.9,False)):
            self.assertIsNone(study.distance(x,0.6,y,matched=True,interpretable=ok)["relative"])
        self.assertEqual(study.distance(.25,.5,.75,matched=True,interpretable=True)["relative"],.5)
        self.assertIsNone(study.distance(None,.5,.75,matched=True,interpretable=True))
        plan=study.plan()
        self.assertEqual([plan[k]["requests"] for k in ("all_arms","ef_subset")],[300,100])
        self.assertEqual(len({row["trial"] for b in plan["blocks"] for row in b["rows"]}),30)

    def test_revision_reconstruction_by_simulated_operator(self):
        with TemporaryDirectory() as d:
            target=Path(d)/"ledger"
            row=simulation.scripted("A","L3-01",variant="simple",folder=target)
            self.assertTrue(row["accepted"])
            self.assertTrue(sessions.audit(target)["intact"])
            with self.assertRaises(FileExistsError):
                simulation.scripted("A","L3-01",folder=target)
            # Changing one event breaks the chain even when the other files survive.
            (target/"002.json").write_bytes(b"{}")
            self.assertEqual(sessions.audit(target)["observation"],a.UNVERIFIED)

    def test_shared_exchange_retains_distinct_operators(self):
        e=simulation.legacy("E")
        f=simulation.legacy("F")
        self.assertEqual(e["packet"],f["packet"])
        self.assertEqual([e["probe_count"],f["probe_count"]],[3,5])
        self.assertTrue(e["outcome"]["accepted"] and f["outcome"]["accepted"])


if __name__=="__main__":
    unittest.main()
