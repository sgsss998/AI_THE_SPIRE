from pathlib import Path
import unittest
from silent_env.action193 import choice_action
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from .survey import CASES,HERE,IDS,campaign,replay,step
from . import edition,session

class PermanentEvents(unittest.TestCase):
    def case(self,i):
        row=campaign.read(CASES/f'{i}.json')
        return replay(edition,row['job'],row['actions'])

    def test_select_undo_then_confirm_one_specific_copy(self):
        e,s,grid=self.case(4053)
        before=session.current_deck(e)
        self.assertFalse(grid.supported_actions[172])
        with self.assertRaises(UnverifiedSemanticsError):s.step(172,frame_id=grid.frame_id,action_version=grid.action_version)
        first=step(s,grid,choice_action(0))
        with self.assertRaises(StaleFrameError):step(s,grid,choice_action(1))
        again=step(s,first,173)
        self.assertEqual(session.current_deck(e),before)
        alternate=step(s,again,choice_action(2))
        selected=int(alternate.state.vector[2684+2]-203)
        done=step(s,alternate,172)
        after=session.current_deck(e)
        self.assertEqual(after[:-1],before[:selected]+before[selected+1:])
        self.assertEqual([i for i,c in enumerate(after) if c[3]],[next(i for i,c in enumerate(before) if c[3])-1])
        self.assertEqual(done.state.vector[3117],next(i+1 for i,c in enumerate(after) if c[3]))
        with self.assertRaises(StaleFrameError):step(s,alternate,172)

    def test_charge_blocks_new_curse_after_removing_only_its_source(self):
        e,s,grid=self.case(3629)
        before=session.current_deck(e)
        old=next(i for i,c in enumerate(before) if e._source._backend.CARD_IDS[c[0]-1]=='Regret')
        pos=grid.state.vector[2684:2748].index(203+old)
        self.assertTrue(grid.policy_mask[choice_action(pos)])
        done=step(s,step(s,grid,choice_action(pos)),172)
        self.assertEqual(session.current_deck(e),before[:old]+before[old+1:])
        self.assertEqual(dict(session.relics(done.state.vector))[session.CHARM],dict(session.relics(grid.state.vector))[session.CHARM]-1)

    def test_tail_revival_changes_state_before_pick(self):
        e,s,f=self.case(7593)
        self.assertEqual(f.page,'WING_PRAYER_CONTINUE')
        self.assertEqual(f.state.vector[:2],(33,66))
        self.assertEqual(f.state.vector[2771],1)
        grid=step(s,f,110)
        self.assertTrue(grid.policy_mask)
        self.assertEqual(grid.state.vector[2771],1)

    def test_live_original_retains_selected_occurrence_and_potion_effect(self):
        row=campaign.read(HERE/'RETAIL_5889_2_discard0.json')
        start,finish=row['rows'][0],row['rows'][-1]
        where=row['selected'];self.assertEqual(start['deck'][where][:2],finish['deck'][where][:2])
        self.assertEqual(finish['deck'][where][2],start['deck'][where][2]+1)
        self.assertTrue(start['belt'][0][2]);self.assertEqual(finish['belt'][0][0],'Potion Slot')
        self.assertEqual(start['belt'][1:],finish['belt'][1:])

    def test_original_random_call_for_every_declared_transform(self):
        data=campaign.read(HERE/'ORIGINAL_RULES.json')
        count=sum(len(s['rows']) for i in IDS if (s:=campaign.read(HERE/'samples'/f'{i}.json'))['task']==1)
        self.assertEqual(len(data['draws']),count)
        self.assertTrue(all(d['native_draw']==d['expected'] and d['native_draw']!=d['source'] for d in data['draws']))
