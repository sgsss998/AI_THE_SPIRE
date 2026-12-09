import unittest
from dataclasses import replace
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from . import source,edition
from .original import TRIALS
from .session import offers
from .verify import pair,trajectories
from ...selection_inventory import belt

class TestPhysicalHandPotions(unittest.TestCase):
    def test_native_purity(self):
        for k in TRIALS:
            if k.startswith('purity-'):
                with self.subTest(k=k):self.assertGreater(pair(k)['uuids'],2)
    def test_native_survivor(self):
        for k in TRIALS:
            if k.startswith('survivor-'):
                with self.subTest(k=k):
                    proof=pair(k)
                    self.assertEqual(proof['rejected_targets'],int(k=='survivor-target'))
    def test_native_retention(self):
        for k in TRIALS:
            if k.startswith('retain-'):
                with self.subTest(k=k):self.assertEqual(pair(k)['rows'][-1]['regen'],0 if k=='retain-drop' else 5)
    def test_original_policy_replays(self):
        data=trajectories()
        self.assertEqual([len(r['resolved']) for r in data.values()],[2,1,2])
        self.assertEqual(sum(r['exact_states'] for r in data.values()),604)
    def test_incomplete_belt_and_stale_packet(self):
        e,s,f=source.at(7000006,8)
        self.assertEqual(offers(e,f),set())
        for index in (70,76,105,106):
            mask=list(f.supported_actions);mask[index]=False
            self.assertIsNone(offers(e,replace(f,supported_actions=tuple(mask))))
        bad=list(f.state.vector);bad[17]=bad[18]
        self.assertIsNone(offers(e,replace(f,state=replace(f.state,vector=tuple(bad)))))
        self.assertIsNone(offers(e,replace(f,engine_steps=f.engine_steps+1)))
    def test_unknown_warning_and_rejected_target(self):
        e,s,f=source.at(7000006,8)
        from .candidate import wrap
        wrapped=wrap(type('Parent',(),dict(make_engine=staticmethod(lambda:e),make_session=staticmethod(lambda x:s),__name__='trial',checks=None)))
        trial=wrapped.make_session(e);trial.used=False
        leftover='separately_unproven'
        result=trial.project(replace(f,action_gaps=(leftover,belt.GAP)))
        self.assertEqual(result.action_gaps,(leftover,));self.assertIsNone(result.policy_mask)
        e,s,f=source.at(7000006,8,edition)
        before=e._raw
        with self.assertRaises((UnverifiedSemanticsError,ValueError)):
            s.step(81,frame_id=f.frame_id,action_version=f.action_version)
        self.assertIs(before,e._raw)
    def test_reusing_stale_bottle_action(self):
        e,s,f=source.at(3000036,18,edition)
        source.step(s,f,71)
        with self.assertRaises((StaleFrameError,UnverifiedSemanticsError,ValueError)):source.step(s,f,71)
if __name__=='__main__':unittest.main()
