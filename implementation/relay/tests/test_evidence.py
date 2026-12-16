"""Retain contradictory readings and compare environment identities before reuse."""
import ctypes,platform,sys,unittest
from copy import deepcopy
from unittest.mock import patch
from field import acceptance as a, repository as repo, judge, judge_guest, adjudication


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree=repo.frozen('reference')
        cls.raw=a.measure(cls.tree,'assessment')
        assert judge.validate(cls.raw,tree=cls.tree,host=a.host())

    def test_different_valid_measured_work_cannot_agree(self):
        other=deepcopy(self.raw)
        op=next(q['reply'] for q in other['metrics']['operations'] if q['op']=='workload')
        op['statements']+=1
        op['read_trace'].append(False)
        other['metrics']['workloads'][0]['statements']+=1
        self.assertTrue(judge.validate(other,tree=self.tree))
        with patch.object(a,'measure',side_effect=[self.raw,other]):
            lost=a.evaluate(self.tree)
        self.assertIsNone(lost['correct'])
        self.assertEqual(lost['observation'],a.INCOMPLETE)
        self.assertEqual(lost['diagnostic']['phase'],'reading agreement')
        self.assertEqual(len(lost['diagnostic']['workers']),2)
        self.assertIn('$.metrics.workloads[0].statements',lost['diagnostic']['differences'])
        self.assertEqual([q['projection'] for q in lost['observations']],list(map(judge.projection,[self.raw,other])))
        with patch.object(a,'measure',side_effect=[self.raw,self.raw,other,other]):
            ok=a.evaluate(self.tree)
            failed=a.evaluate(self.tree,proof=ok)
        self.assertEqual(failed['observation'],a.UNVERIFIED)
        self.assertEqual(failed['diagnostic']['proof'],ok['seal'])
        self.assertEqual(failed['diagnostic']['prior_projection'],judge.projection(self.raw))
        self.assertEqual(failed['diagnostic']['phase'],'proof reproduction')

    def test_runtime_changes_and_worker_errors(self):
        with patch.object(a,'measure',return_value=self.raw):
            ok=a.evaluate(self.tree)
        with patch.object(a,'host',return_value=dict(a.host(),python='other')),patch.object(a,'measure') as call:
            diff=a.evaluate(self.tree,proof=ok)
        call.assert_not_called()
        self.assertEqual(diff['diagnostic']['differences'],['$.host.python'])
        self.assertIsNone(diff['correct'])
        with patch.object(a,'measure',side_effect=[self.raw,OSError('lost worker')]):
            lost=a.evaluate(self.tree)
        self.assertEqual(lost['diagnostic']['workers'][1]['status'],'OSError')
        self.assertEqual(lost['observations'][0]['reading'],self.raw)
        self.assertIsNone(lost['correct'])

    def test_architecture_is_mandatory_and_bound(self):
        for arch in ('','another platform'):
            x=deepcopy(self.raw)
            for row in x['metrics']['workloads']:row['environment']['arch']=arch
            for row in x['metrics']['operations']:
                if row['op']=='workload':row['reply']['environment']['arch']=arch
            self.assertNotEqual(judge.signature(x),judge.signature(self.raw))
            with patch.object(a,'measure',return_value=x):
                lost=a.evaluate(self.tree)
            self.assertFalse(lost['accepted'])
            self.assertIsNone(lost['correct'])

    @unittest.skipUnless(sys.platform=='win32','Windows API')
    def test_empty_wmi_fallback_does_not_remove_architecture(self):
        identity=judge_guest.native_arch()
        with patch.object(platform,'machine',return_value=''),patch.object(platform,'processor',return_value=''):
            self.assertTrue(identity)
            self.assertEqual(identity,a.host()['machine'])
            self.assertEqual(judge_guest.native_arch(),identity)

    def test_false_decision_and_truncated_evidence(self):
        with patch.object(a,'measure',return_value=self.raw):
            row=a.evaluate(self.tree)
        for field,new in [('accepted',False),('eligible',1),('correct',1),('observations',row['observations'][:1])]:
            record=deepcopy(row)
            del record['seal']
            record[field]=new
            with self.assertRaises(ValueError):adjudication.checked_evidence(a.seal(record))
