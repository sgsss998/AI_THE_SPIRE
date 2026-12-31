import unittest
from . import sample,session,verify
from . import alternates

class Wheel(unittest.TestCase):
    def test_original_receipts_and_draws(self):
        source=sample.read(sample.HERE/'NATURAL.json')
        original=sample.read(sample.HERE/'ORIGINAL.json')
        self.assertEqual(original['original_random_draws'],[[1,*source[1]['misc']],[73,*source[2]['relic']]])
        for branch in ('claim','skip','kunai'):
            actual=sample.read(sample.HERE/f'NATIVE_{branch}.json')['rows']
            self.assertEqual([r['choices'] for r in actual[:3]],[['play'],['spin'],['prize!']])
            self.assertEqual(actual[-2]['choices'],['leave'])
            self.assertEqual(actual[-1]['deck'],actual[0]['deck'])
            self.assertEqual(actual[3]['rewards'][0]['relic']['id'],'Kunai' if branch=='kunai' else 'Toxic Egg 2')
    def test_egg_spawn_and_excluded_pickups(self):
        rid=session.prize.events.relic_id
        for item in ('TOXIC_EGG','FROZEN_EGG','MOLTEN_EGG'):
            self.assertTrue(session.eligible(rid(item),48));self.assertFalse(session.eligible(rid(item),49))
        for item in ('BOTTLED_TORNADO','WHETSTONE','WAR_PAINT','PEAR','OLD_COIN'):
            self.assertFalse(session.eligible(rid(item),20))
    def test_public_wheel_and_natural_completion(self):
        a=verify.trial(True);self.assertTrue(a['continued']['terminal']);self.assertEqual((a['continued']['floor'],a['continued']['hp']),(22,0))
    def test_directed_non_egg(self):
        self.assertTrue(alternates.check('KUNAI')['owned'])

if __name__=='__main__':unittest.main()
