from unittest import TestCase
from . import compare_bowl, survey

class SingingBowl(TestCase):
    def test_original_claim_orders(self):
        pairs=[compare_bowl.compare(k) for k in ('health','card','key')]
        self.assertEqual([len(p['states']) for p in pairs],[4,4,5])
        self.assertEqual(pairs[0]['states'][-1]['hp'],(3,74,272))
        self.assertEqual(pairs[1]['states'][-1]['hp'],(1,72,272))
        self.assertEqual(pairs[0]['states'][-1]['menu'],['emerald_key'])
    def test_old_counterexample_finished(self):
        evidence=survey.campaign.read(survey.HERE/'ELITE_BRANCHES.json')
        self.assertEqual(len(evidence['routes']),10)
        self.assertEqual(evidence['continued']['reason'],'loss')
        self.assertTrue(evidence['continued']['determinism']['matched'])
