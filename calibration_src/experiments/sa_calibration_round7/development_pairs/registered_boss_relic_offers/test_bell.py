import gzip,hashlib,json,unittest
from itertools import permutations
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(name):return json.loads((HERE/(name+'.json')).read_bytes())
def sha(name):return hashlib.sha256((HERE/name).read_bytes()).hexdigest()

class BossBell(unittest.TestCase):
    def test_original_choices_and_objects(self):
        tables={2505:['Nunchaku','Pear','Dead Branch'],3515:['Tiny Chest','Singing Bowl','Incense Burner'],4151:['Boot','Pear','Turnip']}
        for i,names in tables.items():
            p=read(f'PAIRED_{i}')
            for k,value in p['original'].items():
                real=read(f'RETAIL_{i}_{k}');self.assertEqual(value['retail'],sha(f'RETAIL_{i}_{k}.json'))
                self.assertEqual(real['source'],read('ORIGINAL_RULES')['retail'])
                rows=real['rows'];self.assertEqual([z[0] for z in rows[2]['shelf']],names)
                self.assertEqual(value['states'][0]['public'],[110,111,112,177])
                self.assertEqual(value['states'][2]['public'],[110,111,112,171])
                self.assertEqual(len(rows),len(value['states']))
                self.assertEqual(rows[-1]['act'],2)
                self.assertEqual(rows[-1]['deck'][:-1],rows[0]['deck'])
                self.assertEqual(rows[-1]['deck'][-1][0],'CurseOfTheBell')
                self.assertEqual(rows[1]['grid'][0],rows[-1]['deck'][-1])
                self.assertEqual(rows[1]['owned'][-1],rows[0]['shelf'][0])
                self.assertEqual(rows[-1]['keys'],rows[0]['keys'])
                for j,row in enumerate(rows[:-1]):
                    if row['label'].startswith('take '):
                        index=int(row['cmd'].split()[1])
                        self.assertEqual(rows[j+1]['owned'][-1][::2],row['shelf'][index][::2])
            orders={tuple(r['order']) for r in p['all_prefixes']}
            self.assertEqual(orders,{a for size in range(4) for a in permutations(range(3),size)})
    def test_warning_and_reconsider(self):
        r=read('RETAIL_4151_reconsider')['rows']
        self.assertEqual([z.get('label') for z in r],['bell','curse','first leave','dismiss warning','take Pear','leave gifts',None])
        self.assertEqual((r[2]['shelf'],r[2]['deck'],r[2]['stats']),(r[4]['shelf'],r[4]['deck'],r[4]['stats']))
        self.assertEqual(r[5]['stats'][:2],[44,86])
        self.assertEqual(r[-1]['stats'],[76,86,149])
    def test_routes_and_safety(self):
        for i,expected in {2505:(716,33,'loss'),3515:(432,18,'unsupported'),4151:(274,19,'unsupported')}.items():
            n=read(f'NATURAL_{i}');p=read(f'PAIRED_{i}')
            self.assertEqual((n['actions'],n['floor'],n['result']),expected)
            self.assertEqual(n['signature'],p['signature']);self.assertTrue(n['repeat']['matched'])
            self.assertEqual(n['partial'],0)
            self.assertEqual(n['archive'],sha(f'ROUTE_{i}.json.gz'))
            with gzip.open(HERE/f'ROUTE_{i}.json.gz','rt') as h:route=json.load(h)
            registered=read(f'INPUT_{i}');self.assertEqual(route['seed'],registered['job']['seed'])
            before=json.loads((HERE.parent/'registered_reward_population'/'cases'/f'{i}.json').read_bytes())
            self.assertEqual(route['actions'][:n['registered']],before['inputs'])
            self.assertEqual(n['source'],registered['input'])
        rejected=read('NEGATIVE')['denied'];self.assertEqual(len(rejected),17);self.assertEqual(len(set(rejected)),17)
if __name__=='__main__':unittest.main()
