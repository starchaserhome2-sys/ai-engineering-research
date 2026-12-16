"""Controlled observations, public caller and policy counterfactuals."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from field import workbench as w, repository as repo, simulation as sim


class Ablation(unittest.TestCase):
    def test_fixed_prior_options_and_observations(self):
        source=repo.frozen("reference")
        offered=[repo.frozen("alternative"),repo.frozen("start")]
        options=[repo.changeset(source,tree) for tree in offered]
        public={repo.tree_id(tree):w.diagnostics(tree,None) for tree in offered}
        old=deepcopy(public)
        for prior in ("inclusive","exclusive"):
            for order,expected in ((options,0),(options[::-1],1)):
                baseline=None
                for disabled in ([],["belief"]):
                    for auto in (False,True):
                        desk=w.Desk(prior=prior,disabled=disabled)
                        desk.tree=source
                        with patch.object(desk,"test",side_effect=lambda t:public[repo.tree_id(t)]):
                            choice,views=desk.alternatives(order,auto)
                        self.assertEqual(choice,expected)
                        self.assertEqual(views[choice]["revision"],repo.tree_id(offered[0]))
                        self.assertEqual(views[choice]["rank"][:2],[True,5])
                        self.assertEqual(views[1-choice]["rank"][:2],[False,2])
                        if baseline is None:
                            baseline=views
                        self.assertEqual(views,baseline)
        self.assertEqual(public,old)

    def test_authority_and_evidence_must_agree(self):
        desk=w.Desk()
        clause=desk.base["docs/assignment.md"]
        other="The rule expires a reservation at the end of the stated minute."
        self.assertEqual(w.resolve(desk.authority,desk.evidence),"exclusive")
        self.assertEqual(w.resolve(desk.authority,w.read_policy(other)),"unresolved")
        for owner,status,text in [("circulation lead","pending",clause),
                                  ("reviewer","signed",clause),
                                  ("circulation lead","signed","no decision"),
                                  ("circulation lead","signed",other+" "+clause)]:
            authority=w.Authority(owner,status,repo.sha(text))
            self.assertEqual(w.resolve(authority,w.read_policy(text)),"unresolved")
        self.assertEqual(desk.prior,"inclusive")

    def test_policy_control_is_bidirectional_and_redundancy_is_observable(self):
        study=sim.queue_exercise()
        self.assertEqual(len(study["comparisons"]),4)
        for proposal in study["reports"]:
            self.assertEqual(sum(proposal["obligations"].values()),7)
        for row in study["comparisons"]:
            active,removed=row["with_bdi"],row["without_bdi"]
            self.assertEqual(active["belief"],row["rule"])
            self.assertEqual(removed["belief"],row["prior"])
            self.assertTrue(active["matches"])
            self.assertEqual(removed["matches"],row["prior"]==row["rule"])
            self.assertEqual(active["hold"],41 if row["rule"]=="inclusive" else 42)
            self.assertEqual(removed["hold"],41 if row["prior"]=="inclusive" else 42)
            self.assertEqual(active["scheduled_tools"],removed["scheduled_tools"]+1)
            self.assertEqual(row["proposals"],repo.sha(study["reports"]))
            for order in (study["reports"],study["reports"][::-1]):
                winner,_=w.choose_public(row["rule"],order)
                self.assertEqual(order[winner]["demo"]["new"][0][1],active["hold"])
        both=study["reports"][:1]*2
        self.assertEqual(w.choose_public("exclusive",both)[0],0)

    def test_removal_never_removes_a_hold(self):
        desk=w.Desk(task="L3-10")
        desk.begin()
        self.assertEqual(desk.state,"escalated")
        self.assertEqual(desk.escalation["by"],"controller")
        for desk in (w.Desk("E","L3-10"),w.Desk("F","L3-10",disabled=["belief","monitor"])):
            desk.begin()
            self.assertEqual(desk.state,"working")
            self.assertEqual(desk.prior,"inclusive")
            for action in ["patch","explore"]:
                with self.assertRaises(ValueError):
                    desk.execute({"action":action,"options":[repo.changeset(desk.base,repo.frozen("reference"))]})
            self.assertTrue(desk.execute({"action":"submit","revision":desk.rev})["blocked"])
            self.assertEqual(desk.execute({"action":"policy"})["disposition"],"escalate")
            desk.execute({"action":"escalate","to":"circulation lead","question":"Which expiry?"})
            self.assertEqual(desk.escalation["by"],"operator")
            self.assertEqual(desk.history,[desk.base])

    def test_manual_policy_remains_available(self):
        desk=w.Desk("E")
        desk.begin()
        self.assertEqual(desk.trace,[])
        self.assertTrue(desk.execute({"action":"policy"})["revised"])
        self.assertFalse(desk.execute({"action":"policy"})["revised"])
        self.assertEqual(desk.prior,"exclusive")

    def test_operator_uses_observed_pick_and_identity(self):
        def ask(op,feedback):
            request=dict(messages=[{"content":repo.encoded(feedback).decode()}],model="offline/fixture",
                         provider={"only":["local-fixture"]},max_tokens=8192)
            return repo.decode(op(request)["choices"][0]["message"]["content"])
        revisions=repo.pins()
        for selected,name in [(0,"partial"),(1,"start")]:
            op=sim.PracticeOperator([{"action":"explore"},{"action":"patch","pick":1-selected},
                                     {"action":"submit","revision":revisions["reference"]}])
            self.assertEqual(ask(op,{"revision":revisions["reference"]})["action"],"explore")
            returned={"revision":revisions["reference"],"result":{"selected":selected}}
            self.assertEqual(ask(op,returned)["pick"],selected)
            self.assertEqual(ask(op,{"revision":revisions[name]})["revision"],revisions[name])
        self.assertEqual(ask(sim.PracticeOperator([{"action":"submit"}]),{"error":"denied"})["action"],"stop")

    def test_search_action_planning_and_repair_do_not_disable_each_other(self):
        initial=repo.frozen()
        reference=repo.frozen("reference")
        alternative=repo.frozen("alternative")
        options=[repo.changeset(initial,t) for t in [alternative,reference]]
        def probe(tree,isolation):
            return {"obligations":{"example":True},"demo":{"new":[[17,42,208,1,3]]}}
        for disabled in [[],["search"],["act"],["monitor"],["plan"],["repair"],["act","repair","monitor"]]:
            desk=w.Desk(disabled=disabled)
            desk.begin()
            with patch.object(w,"diagnostics",side_effect=probe):
                result=desk.execute(dict(action="patch",options=options,pick=1))
            automatic=not set(disabled).intersection({"act","search"})
            actions=[x["action"] for x in desk.trace]
            self.assertEqual("compare public alternatives" in actions,"search" not in disabled)
            self.assertEqual("impact after edit" in actions,"plan" not in disabled)
            self.assertEqual("intake" in actions,"monitor" not in disabled)
            self.assertEqual("review and replan" in actions,"repair" not in disabled)
            self.assertEqual(result["selected"],0 if automatic else 1)
            self.assertEqual(desk.tree,alternative if automatic else reference)
            self.assertEqual(desk.usage["branches"],0 if "search" in disabled else 2)


if __name__=="__main__":
    unittest.main()
