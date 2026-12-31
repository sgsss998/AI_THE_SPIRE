import gzip,json,unittest
from . import adjudicate,forward,complete
from .paired import HERE,campaign
def read_json(path):return json.loads((HERE/path).read_text())
def original(name):return json.load(gzip.open(HERE/(name+'-retail.json.gz'),'rt'))
class Fourth(unittest.TestCase):
    def test_public_replays(self):
        records=adjudicate.verify('PROFILE.json')
        self.assertEqual(len(records),11)
        self.assertTrue(all(not line['unresolved'] for line in records))
        self.assertEqual(sum(line['frames'] for line in records),86)
        before=read_json('PARENT.json')['results']
        for prefix in ('shield-left','shield-right'):
            states=next(g['states'] for g in before if g['case']==prefix)
            self.assertFalse(states[-1]['legal'])
            saved=next(g for g in read_json('PROFILE.json')['results'] if g['case']==prefix)
            self.assertEqual(sum(bool(a) for a in saved['states'][1]['legal']),6)
        menu=read_json('ELITE_REWARD.json')
        self.assertEqual(menu['model_relic'],'SHURIKEN');self.assertEqual(menu['source'][1]['relic']['id'],'Shuriken')
        self.assertEqual(menu['source'][0]['gold'],menu['slots']['110'][1])
        self.assertEqual(menu['legal'],[110,111,112,171])
    def test_two_hearts_and_fatal_turn(self):
        original_result=original('heart-fragile')['rows'][-1]['snapshot']['game_state']
        self.assertEqual((original_result['current_hp'],original_result['combat_state']['monsters'][0]['current_hp']),(0,600))
        original_result=original('victory-complete')['rows'][-1]['snapshot']['game_state']
        self.assertEqual((original_result['current_hp'],original_result['floor'],original_result['screen_state']['victory']),(1,57,True))
        complete.run()
    def test_exhaust_from_predecision(self):
        records=read_json('FORWARD.json')['trials'];observed=set()
        for rec in records:
            self.assertEqual(campaign.sha(HERE/rec['file']),rec['sha'])
            g=json.load(gzip.open(HERE/rec['file'],'rt'))
            for captured,row in zip(g['collection_trace'],rec['turns']):
                state,expected=forward.predict(captured)
                self.assertEqual([[a['id'],a['uuid']] for a in expected],row['observed'])
                if captured['installed_fixes']:
                    changed=dict(captured,internal_seed_48=captured['internal_seed_48']^98368)
                    self.assertEqual(forward.predict(changed),forward.predict(captured))
                if len(row['observed'])==2 and captured['installed_fixes']:
                    observed.add(tuple(a[0] for a in row['observed']))
        self.assertEqual(observed,{('Dazed','Void'),('Void','Dazed')})
    def test_lone_shield_gives_no_block_to_dead_spear(self):
        original_row=original('shield-right-pass')['rows'][3]['snapshot']['game_state']['combat_state']['monsters']
        self.assertEqual([(m['current_hp'],m['block']) for m in original_row],[(125,30),(0,0)])
        old=next(g for g in read_json('EXACT.json')['results'] if g['case']=='shield-right-pass')
        self.assertEqual(old['states'][-1]['checks']['body 1']['model'][-1],30)
        new=next(g for g in read_json('PROFILE.json')['results'] if g['case']=='shield-right-pass')
        self.assertTrue(all(r['checks']['body 1']['ok'] for r in new['states']))
if __name__=='__main__':unittest.main()
