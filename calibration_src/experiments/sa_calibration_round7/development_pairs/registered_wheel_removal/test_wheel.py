import gzip,json,hashlib,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
def doc(key):return json.loads((HERE/(key+'.json')).read_bytes())
def sha(path):return hashlib.sha256((HERE/path).read_bytes()).hexdigest()

class WheelPurge(unittest.TestCase):
    def test_original_inputs_and_duplicates(self):
        proof=doc('PAIRED');self.assertEqual(proof['frames'],33);self.assertEqual(len(proof['paths']),4)
        for label,slot in {'first':1,'second':2,'upgraded':12,'last':20}.items():
            evidence=doc('RETAIL_'+label);rows=evidence['rows'];base=rows[0]['deck'];target=base[slot]
            self.assertEqual(proof['paths'][label]['sha'],sha('RETAIL_'+label+'.json'))
            self.assertEqual(rows[-1]['ui'],'MAP')
            self.assertEqual(rows[0]['rng'],rows[1]['rng']);self.assertEqual(rows[2]['rng'][-1],rows[1]['rng'][-1]+1)
            self.assertTrue(all(row['rng']==rows[2]['rng'] for row in rows[2:]))
            self.assertEqual(rows[2]['wheel'],4)
            confirm=next(row for row in rows if row.get('op')=='confirm')
            self.assertEqual(confirm['preview_uuid'],target[2])
            self.assertEqual(rows[-1]['deck'],[c for c in base if c[2]!=target[2]])
            self.assertEqual([c[0] for c in base if c not in rows[3]['shown']],['AscendersBane','CurseOfTheBell'])
            self.assertEqual(rows[-1]['stats'],[58,86,160,19,2])
        self.assertEqual([x[0] for x in doc('RETAIL_last')['denied']],['deny_cancel','deny_confirm','deny_past_end'])
        undo=next(r for r in doc('RETAIL_upgraded')['rows'] if r.get('op')=='undo')
        self.assertEqual(undo['preview_uuid'],undo['deck'][1][2])
    def test_all_physical_positions(self):
        proof=doc('PAIRED');case=doc('SOURCE');cards=case['before'][-1]['master']
        self.assertEqual([x['permanent_position'] for x in proof['slots']],list(range(1,21)))
        original=[proof['slots'][0]['remaining'][0],*[[cid+1,int(up),*cards[pos][2:]] for cid,up,pos in case['before'][-1]['source_rows']],proof['slots'][0]['remaining'][-1]]
        for row in proof['slots']:
            p=row['permanent_position'];self.assertEqual(len(row['remaining']),21)
            self.assertEqual(row['remaining'],original[:p]+original[p+1:])
        neg=doc('NEGATIVE')['rejected'];self.assertEqual(len(neg),len(set(neg)));self.assertIn('swapped duplicate Strike positions',neg)
    def test_full_trajectory_and_remaining_issue(self):
        run=doc('NATURAL');self.assertTrue(run['determinism']['matched'])
        self.assertEqual((run['actions'],run['floor'],run['reason'],run['incomplete']),(507,33,'loss',1))
        self.assertEqual(run['archive'],sha('ROUTE.json.gz'))
        with gzip.open(HERE/'ROUTE.json.gz','rt') as f:actions=json.load(f)['actions']
        with gzip.open(HERE.parent/'registered_boss_relic_offers'/'ROUTE_4151.json.gz','rt') as f:old=json.load(f)['actions']
        self.assertEqual(actions[:len(old)],old)
        warning=doc('REMAINING_REWARD');self.assertEqual(warning['step'],357);self.assertEqual(warning['after']['belt'],['Fruit Juice','Potion Slot'])
        self.assertEqual(warning['after']['legal'],[105,171])
if __name__=='__main__':unittest.main()
