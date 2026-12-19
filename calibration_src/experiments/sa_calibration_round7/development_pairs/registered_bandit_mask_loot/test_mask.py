import json
from hashlib import sha256
from pathlib import Path
import unittest
HERE=Path(__file__).resolve().parent
def read(name):return json.loads((HERE/(name+'.json')).read_bytes())

class RedMask(unittest.TestCase):
    def test_registered_reward(self):
        r=read('RESULTS')
        self.assertEqual((len(r['branches']),r['original_frames']),(4,28))
        for b in r['branches']:
            doc=read('RETAIL_'+b['branch'])
            self.assertEqual(sha256((HERE/('RETAIL_'+b['branch']+'.json')).read_bytes()).hexdigest(),b['source'])
            self.assertEqual(doc['rows'][0]['options'],['gold','relic','potion','card'])
            first,last=doc['rows'][0],doc['rows'][-1]
            self.assertEqual([z['reward_type'] for z in first['rewards']],['GOLD','RELIC','POTION','CARD'])
            self.assertEqual((first['gold'],first['rewards'][0]['gold'],first['rewards'][1]['relic']['id'],first['rewards'][2]['potion']['id']),(189,26,'Red Mask','SneckoOil'))
            self.assertEqual(last['hp'],46)
            if b['branch']=='pass':
                self.assertEqual((first['gold'],first['deck'],first['belt'],first['relics']),(last['gold'],last['deck'],last['belt'],last['relics']))
            else:
                cards=next(x['cards'] for x in doc['rows'] if x['cards'])
                self.assertEqual([c[:2] for c in cards],[['Caltrops',0],['Quick Slash',0],['Dagger Spray',1]])
                self.assertEqual(len({v[2] for v in cards}),3)
                self.assertEqual(last['gold'],215)
                self.assertIn(last['deck'][-1],cards)
                self.assertEqual(last['relics'][-1],['Red Mask',-1])
    def test_branch_validation(self):
        blocked=read('NEGATIVE')['rejected']
        self.assertCountEqual(blocked,['other enemy encounter','gold','mask','potion','shown card','expired purchase token'])
        result=read('RESULTS')['natural']
        self.assertTrue(result['repeat']['matched'])
        self.assertGreater(result['actions'],391)
if __name__=='__main__':unittest.main()
