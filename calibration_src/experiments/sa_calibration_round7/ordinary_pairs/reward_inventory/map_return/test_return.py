from dataclasses import replace
from unittest import TestCase
from silent_env.runtime import StaleFrameError
from .. import context as c
from . import candidate


class ReturnToReward(TestCase):
    def test_original_and_signed_collision(self):
        report=c.campaign.read(c.HERE/'map_return/RESULT.json')
        self.assertTrue(report['equal_old_vectors'])
        a,b=report['maps']
        self.assertEqual(a['old_sha256'],b['old_sha256']);self.assertNotEqual(a['new_sha256'],b['new_sha256'])
        self.assertEqual(a['actions'],b['actions']);self.assertEqual(report['observed_actions'],5)

    def test_map_belt_reaches_reward_and_next_room(self):
        ed=candidate.wrap(c.base);route=next(r for r in c.routes() if r['seed']==4000025)
        engine,owner,f=c.at(route,ed)
        self.assertNotIn(176,c.legal(f));self.assertIn(171,c.legal(f))
        map_frame=c.step(owner,f,171)
        self.assertIn(176,c.legal(map_frame));self.assertEqual(map_frame.state.vector[-6:],(1,14,20,18,0,0))
        with self.assertRaises(StaleFrameError):c.step(owner,f,171)
        thrown=c.step(owner,map_frame,105)
        self.assertEqual(thrown.state.vector[-6:],map_frame.state.vector[-6:])
        reward=c.step(owner,thrown,176)
        self.assertEqual(reward.state.vector[17:19],(0,27))
        self.assertEqual(reward.state.vector[-6:],(0,)*6)
        take=c.step(owner,reward,110)
        self.assertEqual(take.state.vector[17:19],(14,27))
        preview=c.step(owner,take,171)
        self.assertEqual(preview.state.vector[-6:],(1,20,18,0,0,0))
        altered=list(preview.state.vector);altered[-5:-3]=[0,20]
        corrupt=replace(preview,state=replace(preview.state,vector=tuple(altered)))
        self.assertIn('map_return_inventory',[d['kind'] for d in ed.checks.audit_frame(corrupt)])
        fresh=c.step(owner,preview,110)
        self.assertEqual(fresh.state.vector[3],3);self.assertEqual(fresh.state.vector[-6:],(0,)*6)
        self.assertNotIn(176,c.legal(fresh))
