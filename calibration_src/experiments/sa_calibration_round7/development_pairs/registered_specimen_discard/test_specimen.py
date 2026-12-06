"""Permanent physical regressions for the compulsory discard, duplicate Strikes, corpse intent and five slots."""
import gzip,hashlib,json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(name):return json.loads((HERE/(name+'.json')).read_bytes())
def sha(file):return hashlib.sha256((HERE/file).read_bytes()).hexdigest()

class Specimen(unittest.TestCase):
    def test_original_discard(self):
        p=read('PAIRED')
        self.assertEqual((len(p['branches']),p['frame_count']),(5,26))
        for b in p['branches']:
            c=read('RETAIL_'+b['label']);self.assertEqual(b['original'],sha('RETAIL_'+b['label']+'.json'))
            obj=c['rows'][1]['objects']
            self.assertEqual([(x[0],x[3]) for x in obj['hand']],[('Strike_G',4),('Defend_G',8),('Underhanded Strike',18),('Strike_G',5)])
            self.assertEqual(len({x[2] for x in obj['hand']}),4)
            self.assertEqual([x[0] for x in obj['exhaust']],['AscendersBane'])
            self.assertEqual([x[3] for x in c['rows'][-1]['objects']['discard'][-2:]],[b['discarded_id'],17])
        self.assertEqual({b['discarded_id'] for b in p['branches']},{4,8,18,5})
        self.assertEqual(len(read('RETAIL_first')['errors']),2)
        self.assertEqual(len(read('BRANCHES')['rows']),32)
        self.assertIn('wrong duplicate Strike',read('NEGATIVE')['rejected'])

    def test_dead_parent_and_physical_targets(self):
        samples=read('descendants/PAIRED');self.assertEqual(samples['retail_frames'],14)
        self.assertEqual(samples['original_rule_move_inputs'],100)
        self.assertEqual(samples['alternate_parent_roll'],[73,39,11])
        for b in samples['branches']:
            scores=b['states'][1]['actors']
            self.assertEqual([r[1] for r in scores],[23,0,23,0,35])
            self.assertEqual(scores[1][2],'DEBUFF')
        alt=read('descendants/ALT_PARENT_MOVE')['rows'][1]['actors'][1]
        self.assertEqual((alt['is_gone'],alt['intent'],alt['move_adjusted_damage']),(True,'ATTACK_DEBUFF',18))
        self.assertEqual([z['command'] for z in read('descendants/TERMINAL')['rows'][:-1]],['end','play 4 2','play 3 2','end'])
        self.assertEqual(read('descendants/TERMINAL')['rows'][-1]['hp'],0)
        self.assertTrue(read('descendants/BRANCHES')['rejected_changed_rng'])
        self.assertEqual({r['target'] for r in read('descendants/BRANCHES')['actions'] if 'target' in r},{0,2,4})

    def test_natural_route(self):
        run=read('NATURAL')
        self.assertEqual((run['from_actions'],run['actions'],run['floor'],run['result'],run['partial']),(180,189,16,'loss',0))
        self.assertTrue(run['repeat']['matched'])
        self.assertEqual(run['archive'],sha('ROUTE.json.gz'))
        with gzip.open(HERE/'ROUTE.json.gz','rt') as f:r=json.load(f)
        self.assertEqual(r['actions'][-4:],[170,33,32,170])
        base=read('PICKER_ONLY_NATURAL')
        self.assertEqual((base['actions'],base['cause']),(186,['death_boundary_unknown']))
if __name__=='__main__':unittest.main()
