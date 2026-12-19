"""Permanent registration, native combat, clone, control and complete-run evidence."""
import gzip,json,unittest
from . import source,session,routes
from ...background_native.offscreen_probe import RETAIL
from .original import FOLLOW
H=source.HERE
read=source.campaign.read
def sparse(row):
    v=[0]*3652
    for i,val in row['state_nonzero']:v[i]=val
    return tuple(v)
class LossAndBlock(unittest.TestCase):
    def test_all_thirty_stops_have_adjacent_positions(self):
        family=read(H/'CLASSIFICATION.json');register=source.register()
        self.assertEqual(family['targeted'],len(register));self.assertEqual(family['registered'],170)
        self.assertEqual(set(register),{i for ids in family['groups'].values() for i in ids})
        for r in family['rows']:
            i=r['index'];case=H/'cases'/f'{i}.json';p=read(case)
            self.assertEqual(r['case'],source.campaign.sha(case));self.assertEqual(p['route'],register[i][2]['trace'])
            self.assertEqual(p['before']['steps'],register[i][1]['stop']['before']['engine_steps'])
            self.assertEqual(p['after']['steps'],register[i][1]['stop']['after']['engine_steps'])
        self.assertEqual(family['louse']['curl_after_direct_attack'],list(routes.TARGETS))
    def test_only_direct_attacks_and_actual_target(self):
        family=read(H/'CLASSIFICATION.json');register=source.register()
        for i in family['groups']['louse_death']:
            job,old,row=register[i];a=old['stop']['action'];v=sparse(old['stop']['before'])
            self.assertEqual(bool(session.candidates(v,a)),i in routes.TARGETS,(i,a))
        detail=register[4066][1];v=sparse(detail['stop']['before']);a=detail['stop']['action']
        self.assertEqual([r[0] for r in session.candidates(v,a)],[1])
        pos=1045
        for index,value in [(pos+1,7),(pos+3,1),(pos+6,0),(pos+session.CURL,0),(pos+session.battle.STATUS['CHOKED'],1),(session.FIELD['status_weak'],1),(1253+6*(a%10),0)]:
            changed=list(v);changed[index]=value;self.assertFalse(session.candidates(tuple(changed),a),(index,value))
        for a in (True,-1,1,11,31,70,105,170,223):
            self.assertFalse(session.candidates(v,a),a)
    def test_real_combat_and_each_public_choice(self):
        for i in routes.TARGETS:
            native=read(H/f'RETAIL_{i}.json');stable=read(H/f'FADED_{i}.json');pair=read(H/'paired'/f'{i}.json')
            self.assertEqual(native['source'],RETAIL);self.assertEqual(stable['source'],RETAIL)
            self.assertEqual(source.campaign.sha(H/f'FADED_{i}.json'),pair['settled'])
            self.assertEqual(source.campaign.sha(H/f'RETAIL_{i}.json'),pair['original'])
            self.assertEqual([b['action'] for b in pair['clones']],pair['states'][1]['allowed'])
            self.assertEqual(len(stable['rows']),3)
            for j,(fast,slow,state) in enumerate(zip(native['rows'],stable['rows'],pair['states'])):
                self.assertEqual([c[:2] for c in fast['hand']],[c[:2] for c in slow['hand']])
                self.assertEqual([c[:2] for c in slow['hand']],state['hand'])
                self.assertEqual([m['hp'] for m in fast['actors']],[m['hp'] for m in slow['actors']])
                self.assertEqual([m['block'] for m in slow['actors']],[m['block'] for m in state['objects']])
                for k,m in enumerate(slow['actors']):
                    self.assertEqual(m['gone'],not state['objects'][k]['targetable'])
                    self.assertEqual(state['objects'][k]['internal_prior_corpse'],{'WEAK':1} if i==4066 and k==0 else None)
                    if native['rows'][0]['actors'][k]['hp']>0 and m['gone']:
                        self.assertEqual(m['powers'],{});self.assertEqual(m['block'],0)
            self.assertEqual(pair['actions'][-1],FOLLOW[i])
    def test_original_damage_and_fade_rules(self):
        d=read(H/'ORIGINAL_RULES.json');self.assertEqual(d['retail'],RETAIL)
        names=d['methods']
        on=next(iter(names['powers.CurlUpPower'].values()))['references']
        self.assertTrue(any('currentHealth' in r for r in on) and any('IF_ICMPGE' in r for r in on))
        gain=names['actions.common.GainBlockAction']['update()V']['references']
        self.assertTrue(any('isDying' in r for r in gain) and any('isDead' in r for r in gain))
        fade=names['monsters.AbstractMonster']['updateDeathAnimation()V']['references']
        self.assertTrue(any('ArrayList.clear' in r for r in fade))
    def test_threshold_and_atomic_refusal(self):
        b=read(H/'THRESHOLD.json');self.assertTrue(b['invalid_batch_atomic'] and b['duplicate_denied'])
        self.assertEqual([r['hp'] for r in b['physical'][0]],[7,8,16])
        self.assertEqual([r['block'] for r in b['physical'][1]],[0,0,9])
        self.assertEqual([r['block'] for r in b['physical'][2]],[0,0,4])
    def test_previously_dead_weak_louse(self):
        prior=read(H/'EARLIER_WEAK_4066.json');before,after=prior['rows']
        self.assertEqual(prior['old_step'],104);self.assertEqual(prior['source'],RETAIL)
        self.assertEqual(before['actors'][0]['powers'],{'Weakened':1})
        self.assertEqual(after['actors'][0]['powers'],{});self.assertTrue(after['actors'][0]['gone'])
    def test_same_registered_actions_and_two_replays(self):
        for i in routes.TARGETS:
            b=read(H/'routes'/f'{i}.json');archive=H/'routes'/f'{i}.json.gz'
            self.assertEqual(b['archive'],source.campaign.sha(archive));self.assertTrue(b['repeat']['matched'] and b['continued'])
            old=source.register()[i][1];new=json.loads(gzip.decompress(archive.read_bytes()))
            self.assertEqual(new['actions'][:len(old['actions'])],old['actions'])
            self.assertEqual(new['reason'],'loss' if i in (1114,3086,4066,4759) else 'unsupported')
            self.assertEqual(b['incomplete'],5 if i==4066 else 0)
if __name__=='__main__':unittest.main()
