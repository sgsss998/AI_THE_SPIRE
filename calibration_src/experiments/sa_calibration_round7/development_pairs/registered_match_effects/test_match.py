"""Permanent checks on the five original branches and physical replay receipts."""
import gzip
import hashlib
import json
import unittest
from pathlib import Path
from itertools import permutations

HERE=Path(__file__).resolve().parent
def read(name):return json.loads((HERE/(name+'.json')).read_bytes())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

class RegisteredMatch(unittest.TestCase):
    def test_every_physical_pair(self):
        expected=set(permutations(range(12),2))
        for i in (3637,4368):
            c=read('CASE_'+str(i));r=read('BRANCHES_'+str(i))
            self.assertEqual({(a,b) for a,b,_ in r['pairs']},expected)
            for a,b,card in r['pairs']:
                self.assertEqual(card,c['layout'][a] if c['layout'][a]==c['layout'][b] else None)
            self.assertTrue(all(u['returned_to_map'] for u in r['closings']))
            self.assertEqual({u['hit_last'] for u in r['closings']},{False,True})
        held=read('HELD_PAIRS')
        self.assertEqual({(a,b) for a,b,_ in held['pairs']},expected)
        self.assertEqual({a for a,b in held['midway_drops']},set(range(12)))

    def test_native_cards_and_potions(self):
        report=read('COMPARISON')
        self.assertEqual(len(report['branches']),5)
        self.assertEqual(report['frame_count'],29)
        for proof in report['branches']:
            doc=read(f"RETAIL_{proof['index']}_{proof['label']}")
            self.assertEqual(digest(HERE/f"RETAIL_{proof['index']}_{proof['label']}.json"),proof['source'])
            board=next(r['board'] for r in doc['rows'] if r['board'])
            self.assertEqual(len(set(board['uuids'])),12)
            end=doc['rows'][-1]
            self.assertEqual(end['board']['attempts'],4)
            if proof['won']:
                self.assertEqual(end['deck'][-1][:2],proof['won'])
                self.assertNotIn(end['deck'][-1][2],board['uuids'])
            else:
                self.assertEqual(end['deck'],doc['rows'][0]['deck'])
                self.assertEqual(len(end['options']),12)
        mid=read('RETAIL_4368_dropped_midway')
        at=next(j for j,row in enumerate(mid['rows']) if row.get('label')=='drop0')
        self.assertEqual(mid['rows'][at]['board'],mid['rows'][at+1]['board'])
        self.assertEqual(len(mid['errors']),1)
        self.assertEqual(len(read('RETAIL_4368_kept')['errors']),1)
        self.assertEqual(read('RETAIL_4368_kept')['rows'][-1]['belt'][0][1:],[False,True])

    def test_routes_and_denied(self):
        negative=read('NEGATIVE')['rejected']
        self.assertTrue({'OMAMORI','DARKSTONE_PERIAPT','CERAMIC_FISH','stale pre-discard request','altered maximum HP','unrelated tile changed'}<=set(negative))
        for row in read('NATURAL')['routes']:
            i=row['index'];path=HERE/f'RUN_{i}.json.gz'
            self.assertEqual(digest(path),row['route'])
            with gzip.open(path,'rt') as fp:game=json.load(fp)
            self.assertEqual(game['reason'],'loss')
            self.assertEqual(game['actions'][:row['prefix']],read('CASE_'+str(i))['prefix'])
            self.assertEqual(game['incomplete_action_sets'],0)
            self.assertTrue(game['determinism']['matched'])
            self.assertEqual((game['engine_floor'],len(game['actions'])),(44,693) if i==3637 else (28,362))
if __name__=='__main__':unittest.main()
