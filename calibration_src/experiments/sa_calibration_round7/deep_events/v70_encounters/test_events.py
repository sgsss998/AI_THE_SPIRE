from unittest import TestCase
from . import sample,candidate
class Noncombat(TestCase):
    def test_native_and_all_model_pairings(self):
        a=sample.read(sample.HERE/'AUGMENT.json');m=sample.read(sample.HERE/'MATCH.json')
        native=lambda seed:sample.read(sample.HERE/f'NATIVE_{seed}.json')['rows']
        self.assertEqual(len(a['pairs']),506);self.assertEqual(sum(b['removed'] for b in a['pairs']),44)
        old=native(sample.AUGMENT);self.assertEqual(old[-1]['deck'][:-1],[row for k,row in enumerate(old[0]['deck']) if k not in (1,13)])
        self.assertEqual(old[-1]['deck'][-1][1],'Dagger Throw');self.assertIn(['Omamori',1],old[-1]['relics'])
        table=native(sample.MATCH);self.assertEqual(table[2]['board']['actual'],sample.read(sample.HERE/'MATCH_START.json')['expected'])
        self.assertEqual(table[-1]['deck'][:-1],table[0]['deck']);self.assertEqual(table[-1]['deck'][-1][0],'Clumsy')
        self.assertEqual(len(m['pairs']),132);self.assertEqual(sum(row['hit'] for row in m['pairs']),20)
        goop=native(sample.GOOP);self.assertEqual((goop[-1]['hp'],goop[-1]['gold'],goop[-1]['choices']),(35,47,['leave']))
    def test_public_curse_charge_and_leave(self):
        e,s,f=sample.at(sample.AUGMENT,candidate,349)
        before=f.state.vector;f=sample.step(s,f,122);f=sample.step(s,f,110)
        self.assertEqual(f.state.vector[22],before[22]-1);self.assertEqual(f.state.vector[37],before[37]-1)
        self.assertEqual(sample.keys(f),[110]);self.assertEqual(sample.step(s,f,110).state.vector[6],5)
