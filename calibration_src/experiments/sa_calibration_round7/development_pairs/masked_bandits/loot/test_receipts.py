"""Reject a different trio and mismatched selectable goods at the same actual winning action."""
import gzip
import json
from unittest import TestCase, main
from unittest.mock import patch
from experiments.reward_ui_adapter.adapter import Unsupported
from ....grids.verify import step
from ...following_combat.capture import replay
from .. import baseline
from . import edition,session
from .verify import HERE


class RewardReceipts(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case=next(q for q in baseline.cases() if q['index']==2177)
        cls.actions=json.load(gzip.open(HERE.parent/'route-2177.json.gz'))['actions']

    def test_other_encounter(self):
        engine,public,frame=replay(edition,self.case['job'],self.actions[:-1])
        get_actors=session.rewards.enemy_receipt
        def wrong_encounter(env,steps):
            actors=get_actors(env,steps)
            if not actors:return actors
            return [dict(actor,id='TASKMASTER') if actor['id']=='BEAR' else actor for actor in actors]
        with patch.object(session.rewards,'enemy_receipt',wrong_encounter):
            after=step(public,frame,self.actions[-1])
        self.assertEqual(after.page,'REWARD_UNVERIFIED')
        self.assertNotIsInstance(engine._inner.delegate._reward,session.MaskReward)

    def test_mismatched_price_and_relic(self):
        engine,_,frame=replay(edition,self.case['job'],self.actions)
        actual=engine._inner.delegate._reward
        self.assertEqual(frame.page,'COMBAT_REWARD')
        for kind in (2,4):
            with self.subTest(kind=kind):
                trial=object.__new__(session.MaskReward)
                trial.provider=actual.provider;trial.p=actual.p
                trial.rows=[(r[0],r[1]+1,*r[2:]) if r[0]==kind else r for r in actual.rows]
                with self.assertRaises(Unsupported):trial.preflight()
        self.assertIsNone(actual.preflight())


if __name__=='__main__':main()
