from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import core_pools
from ...death_family.thief_rewards.observation.build import build
from . import source

def run():
    job,r=source.inputs();e,s,f=source.at(source.parent,142)
    with TemporaryDirectory() as tmp: k=build(tmp,source.HERE/'shop_state.cpp','_r7_first_shard_shop')
    names=core_pools()[0]
    def physical():
        data=k.snapshot(e._source._env)
        for key in ('common','uncommon','rare','shop'):
            data[key]=[names[source.REL[i]] for i in data[key]]
        for key in ('card','merchant','potion','relic'):
            a,b,n=data[key];data[key]=[str(int(a)%(1<<64)),str(int(b)%(1<<64)),n]
        return data
    before=physical();f=source.step(s,f,r['actions'][142]);after=physical()
    assert f.page=='SHOP_ROOM'
    dossier=dict(job=job,source=source.campaign.sha(source.ARCHIVE),before=before,after=after)
    source.campaign.write(source.HERE/'POSITION.json',dossier)
    print('cash',f.state.vector[:3],before['bank'],after['bank'],before['bias'],after['bias'],flush=True)
if __name__=='__main__':run()
