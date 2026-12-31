"""Verify controlled original drops, three independent RNG streams, physical menus, and natural replays."""
from experiments.ordinary_reward_hooks193.audit import RETAIL
from . import capture,edition
from .original import controls
from hashlib import sha256

def run():
    p=capture.HERE;read=capture.campaign.read;sha=capture.campaign.sha
    sig=edition.interface_signature().state_sha256
    outcomes=[];positions=0;trials=0
    for i in (1096,2499,3588):
        c=read(p/f'INPUT_{i}.json')
        assert c['source']==sha(capture.survey.HERE/'cases'/f'{i}.json')
        names=['bowl','card','pass']+(['take1','take2'] if i!=1096 else [])
        for name in names:
            path=p/f'ORIGINAL_{i}_{name}.json';t=read(path)
            assert t['status']=='settled' and t['source']==RETAIL and t['controls']==sha256(controls().encode()).hexdigest()
            assert t['registered_source']==sha(p/f'INPUT_{i}.json') and t['fixture_sources']['ReturnedPurse.java']==sha(p/'ReturnedPurse.java')
            assert t['event'][0]['enemies']==['Looter'] and t['event'][0]['cmd']=='play 1 0'
            start,final=t['rows'][0],t['rows'][-1]
            money=[(r['reward_type'],r['gold']) for r in start['rewards'] if r['reward_type'] in ('GOLD','STOLEN_GOLD')]
            assert money==[('STOLEN_GOLD',c['purse']),('GOLD',int(c['physical'][1]['parameters'][0]))]
            assert final['gold']==start['gold']+(sum(amount for _,amount in money) if name!='pass' else 0)
            assert [final['hp']-start['hp'],final['max_hp']-start['max_hp']]==[2*int(name=='bowl')]*2
            if name in ('card','take1','take2'):
                added=final['deck'][len(start['deck']):]
                assert len(added)==1 and added[0][:2]==c['cards'][{'card':0,'take1':1,'take2':2}[name]]
                assert added[0][2] not in {card[2] for card in start['deck']}
            else:assert final['deck']==start['deck']
            for stage in t['rows']:
                if stage['screen']=='CARD_REWARD':
                    assert [x[:2] for x in stage['cards']]==c['cards'] and stage['bowl'] and stage['skip']
            assert all(list(map(int,t['generated'][k]))==c['after_streams'][k] for k in ('card','treasure','potion'))
            assert all(t['generated'][k]==c['after_streams'][k] for k in ('rarity','potion_chance'))
            pair=read(p/f'PAIRED_{i}_{name}.json')
            assert pair['signature']==sig and pair['retail']==sha(path) and len(pair['rows'])+1==len(t['rows'])
            trials+=1;positions+=len(t['rows'])
        route=read(p/f'NATURAL_{i}.json');assert route['signature']==sig and route['trace']==sha(p/f'ROUTE_{i}.json.gz')
        outcomes.append(route)
    negative=read(p/'NEGATIVE.json');assert negative['signature']==sig and all(all(v.values()) for v in negative['cases'].values())
    capture.campaign.write(p/'RESULTS.json',dict(signature=sig,retail=RETAIL,original_runs=trials,positions=positions,
        checked_rights=True,verified_rng_streams=['card','potion','treasure'],negative=sum(len(v) for v in negative['cases'].values()),
        natural=outcomes))
if __name__=='__main__':run()
