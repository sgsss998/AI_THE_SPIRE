from unittest import TestCase
from . import sample


class ChestBrew(TestCase):
    def test_both_observed_original_menus_and_both_drinks(self):
        import json
        recorded=[json.loads(line) for line in sample.JOURNAL.read_text().splitlines()]
        cases=sample.campaign.read(sample.HERE/'BRANCHES.json')
        for index,expected in ((103,[70,105,110,111,171]),(104,[70,105,171])):
            source=recorded[index-1]['before']['raw']['game_state']
            self.assertEqual(source['floor'],9)
            self.assertEqual([(b['id'],b['can_use'],b['can_discard']) for b in source['potions']],
                             [('EntropicBrew',True,True),('Potion Slot',False,False)])
            rows=source['screen_state']['rewards']
            self.assertEqual([r['reward_type'] for r in rows],['RELIC','SAPPHIRE_KEY'] if index==103 else [])
            group=[r for r in cases if r['index']==index]
            self.assertEqual(sorted(x['action'] for x in group),expected)
            paid=next(x for x in group if x['action']==70)
            self.assertEqual(paid['before_rng'][-1],18);self.assertEqual(paid['after_rng'][-1],26)
            self.assertEqual(paid['state'][17:19],[18.,10.])
            self.assertEqual(paid['before_rows'],paid['after_rows'])
            live=sample.campaign.read(sample.HERE/f'ORIGINAL_{index}.json')
            a,b,end=live['receipts']
            self.assertFalse(live['fixture']);self.assertEqual(live['seed'],121543227943717030)
            self.assertEqual(b['belt'],[['EntropicBrew',True,True],['ColorlessPotion',False,True]])
            for field in ['rewards','choices','hp','max','gold','relics']:
                self.assertEqual(a[field],b[field])
            if index==103:self.assertEqual(end['rewards'],[])
            else:self.assertEqual(end['belt'][0],['Potion Slot',False,False])
