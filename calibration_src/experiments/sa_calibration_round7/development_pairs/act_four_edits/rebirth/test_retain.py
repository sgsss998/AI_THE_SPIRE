import json,gzip,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
def load(name):return json.load(gzip.open(HERE/(name+'.json.gz'),'rt'))
def state(row):return row['snapshot']['game_state']
class RebirthRetain(unittest.TestCase):
    def test_native_branches_and_passive_potion(self):
        for label in ('empty','left','right','pointer'):
            data=load(label);self.assertEqual(data['reason'],'complete');rows=data['rows']
            opening=rows[5];g=state(opening);self.assertEqual(g['screen_type'],'HAND_SELECT')
            self.assertEqual([(m['current_hp'],m['half_dead']) for m in g['combat_state']['monsters']],[(0,False),(0,False),(0,True)])
            self.assertTrue(g['screen_state']['can_pick_zero']);self.assertEqual(g['screen_state']['max_cards'],1)
            self.assertFalse(g['potions'][0]['can_use']);self.assertTrue(g['potions'][0]['can_discard'])
            self.assertEqual(state(rows[-1])['combat_state']['monsters'][-1]['current_hp'],320)
            if label=='left':self.assertEqual(state(rows[-1])['potions'][0]['id'],'Potion Slot')
        a=load('pointer')['rows'];selected=lambda i:[c['uuid'] for c in state(a[i])['screen_state']['selected']]
        self.assertNotEqual(selected(6),selected(7));self.assertEqual(selected(8),[])
        self.assertEqual(selected(9),[state(a[8])['screen_state']['hand'][2]['uuid']])
        self.assertIn(selected(9)[0],[c['uuid'] for c in state(a[10])['combat_state']['hand']])
        negative=load('chosen');self.assertEqual(negative['reason']['unavailable'],'choose 1')
    def test_ordinary_path(self):
        d=json.loads((HERE/'BRANCHES.json').read_bytes())
        self.assertEqual(d['root']['mask'],[105,110,111,112,113,114,172])
        for row in d['branches']:
            self.assertEqual(row['after']['monsters'][-1][1],320)
        prior=json.loads((HERE.parent/'camp-wraith_form-first.json').read_bytes())
        new=json.loads((HERE.parent/'paused-first.json').read_bytes())
        self.assertEqual(new['actions'][:len(prior['actions'])],prior['actions'])
        self.assertEqual(prior['end']['gaps'],['death_boundary_unknown'])
        self.assertTrue(new['end']['done']);self.assertEqual(new['end']['hp'],0)
if __name__=='__main__':unittest.main()
