import unittest
from unittest.mock import patch
from . import pairs,source

class OriginalPairSensitivity(unittest.TestCase):
    def corrupt(self,i,what):
        original=pairs.records
        def modified(path):
            rows=original(path)
            if path.name=='QUEUE.jsonl.gz' and what=='missing_queue':
                action='DiscoveryAction' if i==4985 else 'DrawCardAction'
                for r in rows:
                    if r['screen']=='HAND_SELECT':r['pending']=[a for a in r['pending'] if a[0]!=action]
            if path.name=='ACTIONS.jsonl.gz':
                if what=='no_use':
                    r=next(r for r in rows if r['index']==(48 if i==4985 else 169))
                    assert r['command']=='potion use 0'
                    r['legal'].remove(70)
                if what=='changed_offer':
                    r=next(r for r in rows if r['after']['raw']['game_state']['screen_type']=='CARD_REWARD' and r['command']=='key CONFIRM')
                    r['after']['raw']['game_state']['screen_state']['cards'][0]['id']='Reflex'
                if what=='wrong_drawn_copy':
                    r=next(r for r in rows if r['index']==171)
                    h=r['after']['raw']['game_state']['combat_state']['hand']
                    h[-3]['uuid'],h[-1]['uuid']=h[-1]['uuid'],h[-3]['uuid']
            return rows
        with patch.object(pairs,'records',modified),self.assertRaises(AssertionError):
            pairs.validate(i,f'native_{i}')
    def test_archived_findings(self):
        for i in source.CASES:self.assertTrue(source.verify_registered(i)['old'])
    def test_records(self):
        for i in source.CASES:self.assertEqual(i,pairs.validate(i,f'native_{i}')['index'])
    def test_missing_queue(self):
        for i in source.CASES:self.corrupt(i,'missing_queue')
    def test_legal_drink(self):
        for i in source.CASES:self.corrupt(i,'no_use')
    def test_wrong_choice(self):self.corrupt(4985,'changed_offer')
    def test_same_card_wrong_copy(self):self.corrupt(5562,'wrong_drawn_copy')

if __name__=='__main__':unittest.main()
