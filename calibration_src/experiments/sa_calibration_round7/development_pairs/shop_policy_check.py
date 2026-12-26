"""Check that all three actual Sozu shelf clicks remain available and that the corrected policy makes progress."""
from .. import campaign, matching_relic_sets, verified_wheel_and_fish
from ..death_family.verify import to,step
from ..episode import option_row
from ..wall.verify import legal
from . import shop_policy,shop_campaign

def main():
    source=campaign.read(campaign.HERE/'development_pairs'/'SHOP_LOOP.json')
    seed=source['seed'];ed=verified_wheel_and_fish
    e,s,f=to(ed,seed,source['before']);v=f.state.vector
    assert shop_policy.store.stock.SOZU in v[32:112:2]
    buttons=[a for a in legal(f) if (option_row(v,a) or (None,))[0]==3]
    assert len(buttons)==3 and source['observations'][-1]['aid'] in buttons
    blocked=[]
    for a in buttons:
        other,ss,ff=to(ed,seed,source['before'])
        b=step(ss,ff,a)
        assert b.engine_steps==ff.engine_steps and b.state.vector==ff.state.vector and legal(b)==legal(ff)
        blocked.append(dict(action=a,potion=option_row(v,a)[1],gold=b.state.vector[2]))
    a=shop_policy.shop(f,legal(f),62,set())
    assert a in legal(f) and a not in buttons
    z=step(s,f,a)
    assert (z.page,z.state.vector)!=(f.page,v)
    import json
    _,encoded=shop_campaign.worker(dict(index=0,seed=seed,strategy='act3_keys'),ed.__name__,2000)
    row=json.loads(encoded)
    assert len(row['actions'])>len(source['before']) and row['actions'][:len(source['before'])]==source['before']
    assert row['actions'][len(source['before'])] not in buttons and row['determinism']['matched']
    campaign.write(campaign.HERE/'development_pairs'/'SHOP_POLICY.json',dict(seed=seed,edition=ed.__name__,prior='cap',
            prior_actions=source['known_steps'],physically_clickable=blocked,chosen=a,first_change=z.page,
            ending=row['reason'],steps=len(row['actions']),floor=row['engine_floor'],first_issue=row['first_issue'],repeat=row['determinism']))
    print(seed,a,row['reason'],len(row['actions']),row['engine_floor'],flush=True)
if __name__=='__main__':main()
