"""Check the first real fight and the next generated card reward on the newly playable policy branch."""
import gzip
import json
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import core_pools
from ...death_family.thief_rewards.observation.build import build
from ...late_shops.prism import verify as prism
from . import source,edition

def run():
    home=source.HERE;names=core_pools()[0]
    native=json.load(gzip.open(home/'route-493.json.gz'));a=native['actions'];e,s,f=source.at(edition,144)
    with TemporaryDirectory() as tmp:
        orb=build(tmp,prism.HERE/'slot.cpp','_r7_shop_prism_slot')
        game=build(tmp,home/'shop_state.cpp','_r7_first_shard_shop')
    first=None;kind=None
    for i in range(144,len(a)):
        old=f;previous=game.snapshot(e._source._env) if (first and f.state.vector[7]) else None
        f=source.step(s,f,a[i]);v=f.state.vector
        if not first and v[7]:
            index,slots=orb.slots(e._source._env)
            assert slots==v[index]==1
            first=dict(step=i+1,floor=int(v[3]),orb_field=index,public=v[index],physical=slots)
        if first and old.state.vector[7] and not v[7] and not f.done:
            if v[6]!=2:continue
            current=game.snapshot(e._source._env);raw=e._raw.raw_base;ids=e._source._backend.CARD_IDS
            def seeded(data):
                a,b,n=data['card'];return [str(int(a)%(1<<64)),str(int(b)%(1<<64)),n]
            cards=[[ids[int(raw[k+1])-1],int(raw[k+2])] for k in range(322,706,6) if raw[k]==1]
            assert cards
            kind=dict(step=i+1,room=int(raw[8]),page=f.page,stats=list(raw[:16]),held=[[names[source.REL[k]],cnt] for k,cnt in source.relics(raw)],
                      cards=cards,card_start=seeded(previous),card_end=seeded(current),bias_start=previous['bias'],bias_end=current['bias'],
                      preceding_action=a[i],rolls=int(current['card'][2]-previous['card'][2]))
            break
    assert first and kind
    result=dict(signature=edition.interface_signature().state_sha256,route=source.campaign.sha(home/'route-493.json.gz'),first_combat=first,first_reward=kind)
    source.campaign.write(home/'NEXT_FIGHT.json',result)
    print(result,flush=True)
if __name__=='__main__':run()
