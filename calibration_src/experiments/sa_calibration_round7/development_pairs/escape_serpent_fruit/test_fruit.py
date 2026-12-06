import copy
import unittest
from . import session as rules
from .sample import HERE,campaign
from .verify import compare


class FruitContract(unittest.TestCase):
    def setUp(self):
        v=[0]*1761;v[:3]=[35,66,47];v[16]=2;v[18]=rules.FRUIT;v[23]=2
        for j,(ident,counter) in enumerate(sorted(rules.PARTY)):
            v[32+2*j:34+2*j]=[ident,counter]
        self.v=v

    def test_only_proven_belt_and_relics(self):
        self.assertEqual(rules.slot(self.v),1)
        for coord,value in ((16,3),(17,1),(19,1),(18,0),(18,1),(32,12345),(33,3)):
            area=self.v.copy();area[coord]=value
            with self.subTest(coord=coord,value=value):self.assertIsNone(rules.slot(area))

    def test_settlement(self):
        for drink in (False,True):
            settled=self.v.copy();settled[18]=0
            if drink:settled[:2]=[40,71]
            self.assertTrue(rules.settled(self.v,settled,1,drink))
            self.assertFalse(rules.settled(self.v,settled,0,drink))
            for coordinate in (0,1,2,3,17,18,22,32,325,706):
                corrupt=settled.copy();corrupt[coordinate]+=1
                with self.subTest(drink=drink,coordinate=coordinate):
                    self.assertFalse(rules.settled(self.v,corrupt,1,drink))

    def test_no_early_or_double_serpent_settlement(self):
        receipts=campaign.read(HERE/'BRANCHES.json')['branches']
        for b in receipts:
            rows=campaign.read(HERE/f"ORIGINAL_{b['scene']}_{b['op']}.json")['rows']
            if b['scene']=='smoke':rows=rows[1:]
            for frame,truth in zip(b['frames'],rows):
                compare(frame,truth,b['scene'])
                for key in ('hp','gold','deck','belt'):
                    corrupt=copy.deepcopy(frame)
                    if key=='hp':corrupt[key][1]+=5
                    if key=='gold':corrupt[key]+=150
                    if key=='deck':corrupt[key].append(['Doubt',0])
                    if key=='belt':corrupt[key][0]='FRUIT_JUICE'
                    with self.subTest(scene=b['scene'],page=frame['page'],key=key):
                        with self.assertRaises(AssertionError):compare(corrupt,truth,b['scene'])
                if frame['page'] in ('COMBAT_REWARD','SERPENT_ACCEPTED_CONTINUE','SERPENT_LEAVE'):
                    for aid in (70,71,106,110,171):
                        corrupt=copy.deepcopy(frame)
                        if aid in corrupt['choices']:corrupt['choices'].remove(aid)
                        else:corrupt['choices'].append(aid)
                        with self.assertRaises(AssertionError):compare(corrupt,truth,b['scene'])

if __name__=='__main__':unittest.main()
