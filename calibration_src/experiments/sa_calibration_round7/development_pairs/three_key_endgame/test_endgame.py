import gzip
import json
import unittest
from dataclasses import replace
from . import belt, belt_edition, terminal
from .source import HERE,EXISTING,campaign,edition,sim
from .cultist_pair import native

class OriginalDecisions(unittest.TestCase):
    def evidence(self,name):
        with gzip.open(HERE/'cultist_retail'/f'{name}.json.gz','rt') as fd:
            return json.load(fd)
    def test_real_target_and_whole_menu(self):
        original=self.evidence('dex')
        before,casualty,consumed=original['rows']
        self.assertEqual(before['command'],'play 7 1')
        self.assertEqual([m[1] for m in native(before)['monsters']],[11,12,259])
        self.assertEqual([m[1] for m in native(casualty)['monsters']],[11,0,259])
        self.assertEqual(native(casualty)['menu'],[1,3,5,14,34,71,105,106,170])
        self.assertEqual(native(consumed)['powers']-native(casualty)['powers'],2)
        self.assertEqual(native(consumed)['held'],[belt.FAIRY,0])
        self.assertIn('cannot be used',self.evidence('fairy-passive')['reason']['original_error'])
    def test_corpse_animation_without_player_input(self):
        first,death,later=self.evidence('corpse-clock')['rows']
        self.assertEqual(death['command'],'@wait corpse')
        self.assertEqual(native(death),native(later))
        body=lambda r:r['snapshot']['game_state']['combat_state']['monsters'][1]
        self.assertEqual({p['id']:p['amount'] for p in body(death)['powers']},{'Poison':7,'Ritual':5,'Strength':15})
        self.assertEqual(body(later)['powers'],[])
        self.assertTrue(body(death)['is_gone'] and body(later)['is_gone'])
    def test_confirmed_physical_hand_and_deferred_dexterity(self):
        ordinary=self.evidence('picker-dex')['rows']
        before,consumed,selected,after=[native(r) for r in ordinary[2:]]
        self.assertEqual(before['held'],[belt.FAIRY,belt.DEX])
        self.assertEqual(consumed['held'],[belt.FAIRY,0])
        self.assertEqual(consumed['powers'],before['powers'])
        self.assertEqual(after['powers'],before['powers']+2)
        self.assertEqual(selected['selected'][0],before['hand'][0])
        self.assertIn(before['hand'][0],after['discard'])
        original=self.evidence('two-discards')
        self.assertEqual(original['reason'],'complete')
        chosen=[r for r in original['rows'] if len(r['snapshot']['game_state'].get('screen_state',{}).get('selected',[]))==2]
        self.assertTrue(chosen)
    def test_full_twins_replay_and_terminal(self):
        native_twins=json.load(gzip.open(HERE/'TWINS_RETAIL.json.gz','rt'))
        before=campaign.read(HERE/'TWINS_COMPARE.json')
        after=campaign.read(HERE/'TWINS_TERMINAL_PAIR.json')
        self.assertEqual(len(native_twins['rows']),21)
        self.assertEqual(len([r for r in native_twins['rows'] if 'issued' in r]),20)
        self.assertEqual(before['issues'],[{'step':20,'field':'player-powers','original':{'thorns':6,'panache':5},'model':{'panache':0,'thorns':6}}])
        self.assertEqual((after['steps'],after['fields'],after['issues']),(21,262,[]))

class NaturalRoute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.target=campaign.read(HERE/'saved-dex-51.json')
        cls.e,cls.session,cls.frame=sim.at(belt_edition,cls.target['seed'],cls.target['actions'])
    def test_nine_physical_actions_and_reject_ineligible_profiles(self):
        e=self.e;frame=self.frame;raw=e._raw
        self.assertEqual([i for i,b in enumerate(frame.supported_actions) if b],[1,3,5,14,34,71,105,106,170])
        self.assertTrue(belt.certified_belt(frame,raw,e._source._env))
        impossible=tuple(i==24 or b for i,b in enumerate(frame.supported_actions))
        self.assertFalse(belt.awake.fight.checked_bindings(replace(frame,supported_actions=impossible),raw,e._source._env,{1},False))
        no_drink=tuple(i!=71 and b for i,b in enumerate(frame.supported_actions))
        self.assertFalse(belt.certified_belt(replace(frame,supported_actions=no_drink),raw,e._source._env))
        swapped=list(frame.state.vector);swapped[17],swapped[18]=swapped[18],swapped[17]
        self.assertFalse(belt.certified_belt(replace(frame,state=replace(frame.state,vector=tuple(swapped))),raw,e._source._env))

if __name__=='__main__':unittest.main()
