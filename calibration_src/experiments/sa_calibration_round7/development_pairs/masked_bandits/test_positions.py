import json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class TargetTests(unittest.TestCase):
    def test_roster_when_left_middle_or_right_is_defeated(self):
        runs=json.loads((HERE/'ORIGINAL.json').read_text())['cases']
        self.assertEqual(len(runs),5)
        for r in runs:
            xs=r['frames'];victim=xs[1]['gone'].index(True)
            self.assertEqual(xs[1]['hp'][victim],0)
            self.assertEqual(xs[1]['powers'][victim],[])
            self.assertEqual(xs[-1]['gone'],xs[1]['gone'])

    def test_same_attack_can_bind_either_surviving_neighbor(self):
        rows=json.loads((HERE/'RESULT.json').read_text())['items']
        self.assertEqual(len(rows),7)
        for index,hit,first,second in ((2299,4,0,2),(3844,6,0,1)):
            row=next(i for i in rows if i['index']==index)
            original=[c['hp'] for c in row['start']['actors']]
            self.assertEqual([b['target'] for b in row['branches']],[first,second])
            for branch in row['branches']:
                want=original.copy();want[branch['target']]-=hit
                self.assertEqual([c['hp'] for c in branch['after']['actors']],want)
        for row in rows:
            corpses=[a for a in row['start']['actors'] if not a['target']]
            self.assertTrue(corpses and all(c['hp']==0 and not any(c['statuses']) for c in corpses))
            self.assertTrue(row['start']['actions'])
