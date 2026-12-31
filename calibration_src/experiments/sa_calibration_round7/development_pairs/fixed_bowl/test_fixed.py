import unittest
from dataclasses import replace
from ... import campfire_event_and_nightmare as old
from ...wall.verify import legal
from . import session
from .source import at,HERE,campaign
from .verify import one


class BowlCombatOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine,_,cls.frame=at(old,90)

    def test_real_two_drinks_blocked_on_each_screen(self):
        for floor in (4,5):
            receipt=one(floor,'take0')
            self.assertEqual(receipt['counts']['blocked_drink'],2)
            self.assertEqual(receipt['counts']['back'],1)
            self.assertEqual(receipt['counts']['card'],1)

    def test_missing_physical_card_suppresses_acceptance(self):
        f=self.frame;rights=list(f.supported_actions);rights[112]=False
        broken=replace(f,supported_actions=tuple(rights))
        self.assertEqual(session.project(broken,self.engine),broken)
        bad=list(f.state.vector);bad[329]+=1
        other=replace(f,state=replace(f.state,vector=tuple(bad)))
        self.assertEqual(session.project(other,self.engine),other)

    def test_added_potion_use_or_independent_warning_suppresses_acceptance(self):
        f=self.frame;rights=list(f.supported_actions);rights[70]=True
        fake=replace(f,supported_actions=tuple(rights))
        self.assertEqual(session.project(fake,self.engine),fake)
        unrelated=replace(f,action_gaps=(*f.action_gaps,'wrong physical hand'))
        self.assertEqual(session.project(unrelated,self.engine),unrelated)

    def test_card_bound_to_another_real_slot_suppresses_acceptance(self):
        f=self.frame;owner=self.engine._inner.delegate._reward
        self.assertEqual(session.project(f,self.engine).policy_mask,f.supported_actions)
        a,b=owner._actions[110],owner._actions[111]
        try:
            owner._actions[110],owner._actions[111]=b,a
            self.assertIs(session.project(f,self.engine),f)
        finally:
            owner._actions[110],owner._actions[111]=a,b

    def test_six_legacy_screens_and_all_reward_outcomes(self):
        result=campaign.read(HERE/'RESULT.json')
        self.assertEqual([x['index'] for x in result['six']],[89,90,91,157,158,159])
        self.assertEqual(result['terminal_stats'][0],0)
        self.assertEqual(result['operations']['blocked_drink'],4)
        self.assertEqual(result['operations']['card'],6)
        self.assertEqual(result['operations']['bowl'],4)
        self.assertEqual(result['operations']['discard'],4)
