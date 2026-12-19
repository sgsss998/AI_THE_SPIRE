import unittest
from .original import HERE, campaign
from . import edition
from ..angry_deaths.baseline import HERE as FIRST
from ..following_combat.capture import replay,step
from ...wall.verify import legal


class AngryDiscardTests(unittest.TestCase):
    def test_one_selected_preserves_source_and_targets(self):
        row = campaign.read(FIRST/'routes/1732.json')
        engine, session, frame = replay(edition, row['job'], row['inputs'])
        self.assertEqual(legal(frame), [110,111,112,113,114,115,179])
        before = frame.state.vector[993:1253]
        frame = step(session,frame,110)
        self.assertEqual(engine._raw.hand_order.selected, (1,0))
        self.assertEqual(legal(frame), [172,179,180])
        self.assertEqual(frame.state.vector[993:1253], before)
        frame = step(session,frame,179)
        self.assertEqual(engine._raw.hand_order.selected,(0,))
        self.assertEqual(engine._raw.hand_order.remaining[-1],1)
        self.assertNotIn(172,legal(frame))

    def test_all_original_physical_results(self):
        original = campaign.read(HERE/'LIVE_DISCARD.json')['rows']
        trial = campaign.read(HERE/'BRANCHES.json')
        self.assertEqual(len(trial),42)
        self.assertEqual([{k:r[k] for k in ('first','second','hand','discard')} for r in trial],original)
        self.assertTrue(all(len(r['undos'])==3 for r in trial))
        self.assertEqual(len(campaign.read(HERE/'SINGLE.json')),9)

    def test_registered_run_finishes(self):
        route = campaign.read(HERE/'ROUTE.json')
        self.assertEqual((route['reason'], route['engine_floor'],len(route['actions'])),('loss',5,238))
        self.assertIsNone(route['first_partial'])
