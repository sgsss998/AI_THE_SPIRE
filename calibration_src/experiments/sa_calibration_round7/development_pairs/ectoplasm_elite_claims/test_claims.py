import unittest
from . import edition,paired,session,source

class TestRewardClaims(unittest.TestCase):
    def test_three_recorded_command_failures(self):
        for index in source.CASES:
            with self.subTest(index=index):
                j,record,_=source.source(index)
                e,s,f=source.at(index)
                with self.assertRaisesRegex(Exception,record['exception'].split(': ',1)[-1]):
                    source.step(s,f,record['stop']['action'])
                e,s,f=source.at(index,edition)
                previous=f
                f=source.step(s,f,record['stop']['action'])
                self.assertEqual(f.page,'COMBAT_REWARD')
                self.assertEqual(f.action_gaps,())
                with self.assertRaises(Exception):source.step(s,previous,record['stop']['action'])

    def test_original_pickup_orders(self):
        for name in ('cash_key_settled','before_bowl','bowl','before_egg','egg'):
            with self.subTest(name=name):self.assertTrue(paired.run(name)['checked'])

    def test_out_of_scope_owners(self):
        for owner in (None,object(),tuple()):
            self.assertIsNone(session.replacement(owner))

    def test_transient_key_receipt_is_not_settled(self):
        read=source.campaign.read
        earlier=read(source.HERE/'ORIGINAL_cash_key.json')['rows'][-1]
        later=read(source.HERE/'ORIGINAL_cash_key_settled.json')
        out=later['rows'][-1]
        self.assertEqual((earlier['options'],earlier['keys'][-1]),([],False))
        self.assertEqual((out['options'],out['keys'][-1]),([],True))
        self.assertEqual([r['sent'] for r in later['rows'][:-1]],['choose 0','choose 1'])
        self.assertEqual((earlier['hp'],earlier['gold'],earlier['deck']),(out['hp'],out['gold'],out['deck']))

if __name__=='__main__':unittest.main()
