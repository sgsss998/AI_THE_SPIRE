"""Stage the three retained physical reward inventories in the original game; every click is a retail command."""
import json
from ..discovery_mechanics import live
from ..elite_modifiers import original as elite_fixture
from ..reward_cohort import original as chest_fixture
from ..following_combat.capture import legal
from ...event_results.session import deck,relics
from ...shop_range.audit import REL
from ..elite_modifiers.paired_orders import POTIONS
from . import source

PLANS = {
    'chest_gold':(5783,['gold']),
    'chest_relic':(5783,['relic']),
    'chest_key':(5783,['sapphire_key']),
    'bowl':(5965,['relic','card','bowl']),
    'bowl_card':(5965,['relic','card','@0']),
    'before_bowl':(5965,['card','@0','relic']),
    'egg':(7039,['relic','card','@0']),
    'before_egg':(7039,['card','@0','relic']),
}

def config(index):
    e,_,f=source.at(index);v=f.state.vector
    rows=e._inner.delegate._reward.rows
    lookup=chest_fixture.relic_class
    ids=e._source._backend.CARD_IDS;job,_record,_shard=source.source(index)
    cfg=dict(seed=str(job['seed']),stats=[int(n) for n in v[:5]],keys=[int(n) for n in v[12:15]],
             deck=[[ids[int(c)-1],int(u)] for c,u in deck(v)],belt=[POTIONS.get(int(w)) for w in v[17:17+int(v[16])]],
             held=[[lookup(REL[int(k)]),int(n)] for k,n in relics(v)])
    if index==5783:
        cfg.update(chest=True,offers=[['GOLD',int(x)] if k==4 else ['RELIC',lookup(REL[int(x)])] if k==2 else ['KEY',2] for k,x in rows if k!=6])
    else:
        drop=next(int(r[1]) for r in rows if r[0]==2)
        cfg.update(green=any(r[0]==5 for r in rows),drop=lookup(REL[drop]),potion=next((POTIONS[int(r[1])] for r in rows if r[0]==3),None),
                   cards=[[ids[int(r[1])-1],int(r[2])] for r in rows if r[0]==1])
    return job,cfg

def run(label):
    index,commands=PLANS[label];job,cfg=config(index)
    filename=source.HERE/f'ORIGINAL_{label}.json'
    if filename.exists():
        cached=source.campaign.read(filename)
        assert cached['initial']==cfg and cached['status']=='settled' and cached['plan']==commands
        return
    src=chest_fixture.HERE/'RelicOffer.java' if index==5783 else elite_fixture.HERE/'FixtureInventory.java'
    prop='relicOffer' if index==5783 else 'inventory'
    def prepare(root,display):
        (root/'start').write_text(json.dumps(cfg))
        (root/'plan').write_text(json.dumps(dict(display=display,choices=commands,floor=cfg['stats'][3])))
        return ['-Dspire.r7.'+prop+'='+str(root/'start')]
    result=live.run(job['seed'],'verified-claim-'+label,[src],elite_fixture.HERE/'peer.py',prepare)
    assert len(result['rows'])==len(commands)+1
    result.update(job=job,initial=cfg,plan=commands,peer_sha256=source.campaign.sha(elite_fixture.HERE/'peer.py'))
    source.campaign.write(filename,result)
    print(label,[(row['options'],row['gold'],row['hp']) for row in result['rows']],flush=True)
if __name__=='__main__':
    import sys
    for label in sys.argv[1:] or PLANS:run(label)
