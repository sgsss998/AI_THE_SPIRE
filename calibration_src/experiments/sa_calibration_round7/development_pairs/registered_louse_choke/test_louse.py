import unittest,gzip,json
from . import source
from ...background_native.offscreen_probe import RETAIL
H=source.HERE;c=source.campaign
class PhysicalLouse(unittest.TestCase):
    def test_three_deaths_leave_no_block(self):
        for i in source.CHOKE:
            old=c.read(H/f'SOURCE_{i}.json');native=c.read(H/f'RETAIL_{i}.json');pair=c.read(H/f'PAIR_{i}.json')
            self.assertEqual(native['source'],RETAIL);self.assertEqual(pair['source'],c.sha(H/f'RETAIL_{i}.json'))
            j=next(j for j,m in enumerate(old['before']['rows']['rows']) if m['powers'].get('CHOKED'))
            self.assertGreater(old['after']['rows']['rows'][j]['block'],0)
            real=native['rows'][1]['actors'][j];actual=pair['states'][1]['objects'][j]
            self.assertEqual((real['hp'],real['block'],real['powers'],real['gone']),(0,0,{},True))
            self.assertEqual((actual['hp'],actual['block'],actual['powers'],actual['internal_remaining']),(0,0,{},{}))
    def test_shiv_order_control_and_nonlethal(self):
        n=c.read(H/'RETAIL_3311_control.json');b,a,end=[r['actors'][1] for r in n['rows']]
        self.assertEqual([(x['hp'],x['block']) for x in (b,a,end)],[(4,12),(1,6),(0,0)])
        self.assertEqual(c.read(H/'RETAIL_3311_early.json')['rows'][1]['actors'][1]['block'],0)
        negative=c.read(H/'CONTROLS.json');self.assertTrue(all(negative[x] for x in ('wrong_owner_denied','duplicate_denied','bad_shuffle_denied','wrong_card_order_denied')))
    def test_horn_after_base_cost_and_same_draw(self):
        for i,energy,drawn in ((2076,2,'Defend_G'),(4741,5,'Strike_G')):
            case=c.read(H/f'PAIR_{i}.json')['states'][1]
            self.assertEqual(case['energy'],energy);self.assertEqual(case['piles']['hand'][-1][0],drawn)
            self.assertEqual(len(case['piles']['hand']),5)
    def test_every_restored_binding_works(self):
        for i in source.TARGETS:
            d=c.read(H/f'PAIR_{i}.json');self.assertEqual(d['states'][1]['public'],[z['action'] for z in d['clones']])
    def test_registered_repeated_routes_and_rewards(self):
        for i in source.TARGETS:
            job,old,_=source.register()[i];s=c.read(H/'routes'/f'{i}.json')
            r=json.loads(gzip.decompress((H/'routes'/f'{i}.json.gz').read_bytes()))
            self.assertTrue(s['continued'] and s['repeat']['matched']);self.assertEqual(s['incomplete'],0)
            self.assertEqual(old['actions'],r['actions'][:len(old['actions'])])
            self.assertEqual(s['reason'],'unsupported' if i==2076 else 'loss')
            end=c.read(H/f'ROOM_END_{i}.json')
            self.assertEqual(end['edges'][-1]['to_page'],'COMBAT_REWARD')
        self.assertEqual(c.read(H/'VICTORY_MODEL.json')['cards'],[['Deflect',0],['Acrobatics',0],['Prepared',0]])
        self.assertEqual(c.read(H/'VICTORY_MODEL.json')['gold'],[11])
        for i in source.CHOKE:
            d=c.read(H/f'LOOT_PAIR_{i}.json');self.assertEqual(d['original'],c.sha(H/f'LOOT_{i}.json'));self.assertGreater(len(d['cards']),0)
    def test_original_rule_provenance(self):
        d=c.read(H/'ORIGINAL_RULES.json');self.assertEqual(d['retail'],RETAIL)
        refs=next(iter(d['methods']['monsters.AbstractMonster']['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V']['references']),None)
        self.assertTrue(refs)
if __name__=='__main__':unittest.main()
