from copy import deepcopy
from dataclasses import replace
import unittest
from . import controls,compare,source

class PhysicalBowlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine,_,cls.frame,cls.row=source.reached()
    def rejected(self,row=None,frame=None):
        row=row or self.row;frame=frame or self.frame
        with self.assertRaises(controls.BindingError):controls.menu(row,frame,self.engine)
        report=compare.methods.inspect(frame,self.engine,row)
        self.assertTrue(report['unbound'])
        if frame.supported_actions[113]:self.assertIn(113,report['unmatched_model_actions'])
        else:self.assertIn(113,[x['retail_action'] for x in report['missing']])
    def altered(self,change):
        row=deepcopy(self.row)
        change(row['before']['raw']['game_state'])
        self.rejected(row)
    def test_repeated_original_card_uuid(self):
        def duplicate(g):
            c=g['screen_state']['cards'];c[1]['uuid']=c[0]['uuid']
        self.altered(duplicate)
    def test_indistinguishable_faces_need_independent_instance(self):
        def duplicate(g):
            c=g['screen_state']['cards'];b=c[1]['uuid'];c[1]=dict(c[0],uuid=b);g['choice_list'][1]=g['choice_list'][0]
        self.altered(duplicate)
    def test_missing_duplicate_or_wrongly_positioned_bowl(self):
        for mode in ('missing','duplicate','disabled','wrong','no relic'):
            def mutate(g):
                if mode=='missing':g['choice_list'].pop()
                elif mode=='duplicate':g['choice_list'].append('bowl')
                elif mode=='disabled':g['screen_state']['bowl_available']=False
                elif mode=='no relic':g['relics']=[r for r in g['relics'] if r['id']!='Singing Bowl']
                else:g['choice_list'][-2:]=reversed(g['choice_list'][-2:])
            with self.subTest(mode=mode):self.altered(mutate)
    def test_wrong_or_missing_physical_button(self):
        f=self.frame;mask=list(f.supported_actions);mask[113]=False
        self.rejected(frame=replace(f,supported_actions=tuple(mask)))
        row=deepcopy(self.row);row['legal'].remove(113);self.rejected(row)
        owner=self.engine._inner.delegate._reward;before=owner._actions[113]
        try:
            owner._actions[113]=('bowl',84)
            self.rejected()
        finally:owner._actions[113]=before
    def test_swapped_objects_or_public_faces(self):
        def reordered(g):
            cards=g['screen_state']['cards'];cards[0],cards[1]=cards[1],cards[0]
            g['choice_list'][0],g['choice_list'][1]=g['choice_list'][1],g['choice_list'][0]
        self.altered(reordered)
        v=list(self.frame.state.vector);v[323],v[329]=v[329],v[323]
        self.rejected(frame=replace(self.frame,state=replace(self.frame.state,vector=tuple(v))))
    def test_forward_and_reverse_against_native_outcome(self):
        r=self.row;f=self.frame;e=self.engine
        self.assertEqual(compare.methods.original_action(r,f,e)[0],111)
        self.assertEqual(compare.methods.model_to_original(111,r,f,e),'choose 1')
        self.assertEqual(compare.methods.model_to_original(113,r,f,e),'choose 3')
        wrong=dict(r,aid=113)
        self.assertIsNone(compare.methods.original_action(wrong,f,e)[0])
        self.assertIsNone(compare.methods.model_to_original(117,r,f,e))
        self.assertEqual(source.campaign.read(source.HERE/'LIVE_BRANCH.json')['branch']['command'],'choose 3')
