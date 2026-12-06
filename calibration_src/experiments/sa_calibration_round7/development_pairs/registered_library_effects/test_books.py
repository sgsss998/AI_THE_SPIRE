import json
import unittest
from hashlib import sha256
from pathlib import Path
P=Path(__file__).resolve().parent
def read(name):return json.loads((P/(name+'.json')).read_bytes())
class OriginalBooks(unittest.TestCase):
    def test_every_original_book(self):
        result=read('RESULTS');rows=result['original_branches']
        self.assertEqual((len(rows),sum(r['states'] for r in rows)),(5,24))
        self.assertEqual({r['case'] for r in rows},{3080,3335,3441,3637})
        for r in rows:
            path=P/f"ORIGINAL_{r['case']}_{r['branch']}.json"
            self.assertEqual(r['native'],sha256(path.read_bytes()).hexdigest())
            self.assertEqual(len(set(c[2] for c in r['original_objects'])),20)
            self.assertEqual([c[:2] for c in r['original_objects']],r['model_offer'])
        self.assertEqual(len(result['physical_choices']),100)
        for n in (3080,3335,3441,3637):
            offered=read(f'SOURCE_{n}')['offers']
            for dropped in ([False,True] if n==3335 else [False]):
                moves=[r for r in result['physical_choices'] if r['index']==n and r['dropped']==dropped]
                self.assertEqual([r['position'] for r in moves],list(range(20)))
                self.assertEqual([r['card'] for r in moves],offered)
    def test_native_rights_and_neutral_hooks(self):
        potion=read('ORIGINAL_3335_keep');rows=potion['rows']
        self.assertEqual(rows[1]['belt'][0],['SteroidPotion',False,True])
        self.assertEqual(len(potion['rejected']),2)
        first=read('ORIGINAL_3335_discard')['rows'];self.assertEqual(first[1]['cards'],first[2]['cards'])
        self.assertEqual(first[2]['belt'][0],['Potion Slot',False,False])
        effects=read('ORIGINAL_HOOKS')
        self.assertEqual(sum(r['hooks']==['AbstractRelic']*5 for r in effects['relics'].values()),173)
        self.assertEqual(sum(r['hooks']==['AbstractPotion']*2 for r in effects['potions'].values()),29)
        self.assertTrue(read('NEGATIVE')['unchanged_after_denied'])
        self.assertGreaterEqual(len(read('NEGATIVE')['rejected']),16)
    def test_original_route_extensions(self):
        results=read('RESULTS')
        for game in results['natural']:
            self.assertTrue(game['unchanged_prefix'])
            self.assertGreater(game['decisions'],game['old_boundary'])
            self.assertEqual(game['reason'],'unsupported' if game['index']==3637 else 'loss')
            self.assertEqual(game['partial'],0)
if __name__=='__main__':unittest.main()
