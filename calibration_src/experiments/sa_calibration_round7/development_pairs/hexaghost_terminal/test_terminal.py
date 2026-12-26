import gzip,json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent

class TestHexaghostTerminal(unittest.TestCase):
    def test_original_twins(self):
        for hp,ending in ((3,[0,0,15,4,5]),(7,[1,0,16,6,6])):
            with self.subTest(hp=hp):
                rows=json.load(gzip.open(HERE/f'original-hp{hp}.json.gz'))['rows']
                self.assertEqual([r['command'] for r in rows],['end',None])
                self.assertEqual(rows[0]['physical'][:5],[hp,10,15,4,5])
                self.assertEqual(rows[1]['physical'][:5],ending)
                self.assertEqual(rows[1]['physical'][5]-rows[0]['physical'][5],int(hp==7))

    def test_public_and_physical_decision(self):
        old=json.loads((HERE/'PARENT.json').read_text())
        new=json.loads((HERE/'RESULT.json').read_text())
        self.assertEqual((old['replay']['first_problem']['index'],new['replay']['first_problem']),(213,None))
        self.assertTrue(new['replay']['passing_in_measured_scope'])
        self.assertEqual(new['replay']['unbound_or_different'],[])
        self.assertEqual(new['focus']['after']['public'],[3,12,1])
        self.assertEqual(new['focus']['before']['physical'][4:7],new['focus']['after']['physical'][4:7])
        self.assertEqual([r['correction'] for r in new['twins']],[True,False,False])
        self.assertEqual(old['surviving_sears'],new['surviving_sears'])
        self.assertEqual(set(new['surviving_sears']),{'159','168','182','193','202'})
