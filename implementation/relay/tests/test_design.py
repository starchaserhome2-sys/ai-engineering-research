import unittest,collections
from field import catalog,direct,design,expedition,studio,repository,dialogue
class Registration(unittest.TestCase):
    def test_matrix(self):
        plan=design.register("research")
        slots=plan["slots"]
        self.assertEqual(len(plan["within"]),7)
        self.assertEqual(len(plan["across"]),3)
        self.assertEqual(len(set(s["id"] for s in slots)),156)
        self.assertEqual(len(slots),156)
        self.assertEqual({(q["assignment"],q["model"],q["arm"]) for q in slots[:144]},
             {(k,m,a) for k in catalog.catalog() for m in direct.LIMITS for a in "ABCDEF"})
        self.assertTrue(all(s["phase"]=="principal" for s in slots[:144]))
        self.assertTrue(all(s["phase"]=="repeat" and s["arm"] in "AEF" for s in slots[144:]))
        for row,mate in zip(slots[::2],slots[1::2]):
            self.assertEqual(row["assignment"],mate["assignment"])
            self.assertEqual(row["arm"],mate["arm"])
            self.assertNotEqual(row["model"],mate["model"])
        for i in range(6):
            self.assertEqual(collections.Counter(q["arm"] for q in slots[2*i:144:12]),{a:2 for a in "ABCDEF"})
    def test_fair_input(self):
        for key in catalog.catalog():
            packets=[studio.Studio(key,a).opening() for a in "ABCDEF"]
            for label in ("ticket","assignment","files","revision"):
                self.assertEqual(len({repository.sha(q[label]) for q in packets}),1)
            self.assertEqual(set(packets[0]["tools"]),set(studio.BASIC))
            self.assertEqual(set(packets[4]["tools"]),set(packets[5]["tools"]))
            for packet in packets:
                self.assertNotIn("requirements",packet["ticket"])
    def test_profile_and_file_isolation(self):
        for model in direct.LIMITS:
            for arm in "AEF":
                env=studio.Studio("L3-01",arm)
                obj=dialogue.Context(env.opening())
                raw,_=obj.prepare(env,direct.profile(model))
                req=repository.decode(raw)
                self.assertIn("tools",req)
                self.assertEqual(req["model"],model)
                self.assertTrue(req["stream"])
                self.assertNotIn("judge_guest.py",raw.decode())
                self.assertNotIn("states/reference",raw.decode())
                self.assertNotIn("assignments.json",raw.decode())
if __name__=="__main__":unittest.main()
