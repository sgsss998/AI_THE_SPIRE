import unittest
from . import verify,evidence,session
class SevenTargets(unittest.TestCase):
    def test_both_split_orders_route_each_farthest_living_actor(self):
        for r in evidence.read():
            action=34 if r['seed']==evidence.SEEDS[0] else 204
            result=verify.trial((r,action))
            self.assertEqual(result['physical_position'],2 if action==34 else 6)
    def test_all_target_gaps_stay_closed(self):
        verify.check_never_target_ghosts()
    def test_card_and_belt_numbering(self):
        self.assertEqual([session.coordinate(10+10*i) for i in range(4)],[10,30,40,203])
        self.assertEqual([session.coordinate(75+5*i) for i in range(4)],[75,85,90,218])

class ModelContract(unittest.TestCase):
    def test_extra_coordinates_and_unrelated_native_controls(self):
        from .coordinates import decode,encode,parse_command,Input
        for target in (5,6):
            for kind,count in (('play',10),('potion',5)):
                for item in range(count):
                    self.assertEqual(decode(encode(kind,item,target)),Input(kind,item,target))
        self.assertEqual(parse_command('play 10 6'),Input('play',9,6))
        self.assertEqual(parse_command('potion use 4 5'),Input('potion',4,5))
        self.assertIsNone(parse_command(170))
        self.assertIsNone(parse_command('end'))
    def test_live_mask_corruption_and_physical_translator(self):
        from .verify_contract import cases
        self.assertEqual(len(cases()),15)
