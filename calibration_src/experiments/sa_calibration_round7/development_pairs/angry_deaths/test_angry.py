import unittest
from .baseline import HERE,campaign,cohort
from . import edition,session
from ..following_combat.capture import replay

class AngryDeaths(unittest.TestCase):
    def test_lethal_normal_gain_cancelled(self):
        trace=[[0,[5,0,1,2,0,0,1]],[1,[2,0,3,2,0,0,1]],[1,[0,0,5,2,0,0,0]]]
        self.assertEqual(session.correction(trace),3)
        duplicate=[*trace[:-1],[1,[0,0,7,2,0,0,0]]]
        self.assertIsNone(session.correction(duplicate))
        self.assertIsNone(session.correction(trace[:-1]))
        self.assertIsNone(session.correction([]))
    def test_lethal_poison_or_choke_leaves_strength(self):
        event=[[0,[3,0,-2,2,3,0,1]],[1,[0,0,-2,2,2,0,0]]]
        self.assertEqual(session.correction(event),-2)
    def test_original_model_state_and_disallowed_target(self):
        r=campaign.read(cohort.HERE/'cases/1282.json')
        e,s,f=replay(edition,r['job'],r['prefix'])
        slot=2;self.assertIsNotNone(f.policy_mask)
        self.assertEqual(f.state.vector[993+52*slot+session.STRENGTH],8)
        self.assertEqual(e._raw.raw_base[993+52*slot+session.STRENGTH],10)
        self.assertFalse(any(f.supported_actions[10+10*slot:20+10*slot]))
        self.assertFalse(any(f.supported_actions[75+5*slot:80+5*slot]))
    def test_original_callbacks_independently_match(self):
        proof=campaign.read(HERE/'ORIGINAL.json')
        self.assertEqual(len(proof['rows']),29)
        self.assertTrue(all(x['expected']==x['retail_strength'] for x in proof['rows']))
