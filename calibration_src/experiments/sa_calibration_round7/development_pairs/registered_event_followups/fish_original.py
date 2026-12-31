"""Restore pre-event relic pools and RNG. The retail Big Fish event chooses its own relic."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import core_pools
from ..event_deck_selection import original as events,live
from ..floor_ten_shop import position as shop
from ..registered_permanent_grids import astrolabe_original as astro
from . import capture

def run(i):
    case=capture.campaign.read(capture.HERE/f'CASE_{i}.json')
    job=case['job']
    e,s,f=capture.capture.replay(capture.edition,job,case['actions'][:-1])
    snap=case['menus'][1]['before']
    names=core_pools()[0]
    with TemporaryDirectory() as tmp:
        k=shop.build(tmp,shop.source.HERE/'shop_state.cpp','_r7_first_shard_shop')
        physical=k.snapshot(e._source._env)
    pools={key:[names[shop.source.REL[h]] for h in physical[key]] for key in ('common','uncommon','rare','shop')}
    v=e._raw.raw_base
    cfg=dict(seed=str(job['seed']),stats=list(v[:26]),keys=list(map(int,v[12:15])),deck=snap['deck'],
             held=[[astro.equipment.relic_class(n),count] for n,count in snap['relics']],refs=[0,0,0],
             belt=snap['belt'],rng=astro.words(astro.observer().audit(e._source._env)['all_rng'][6]),
             event='exordium.BigFish',pools=pools,relic_rng=physical['relic'])
    def prepare(root,display):
        target=root/'plan';target.write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(target)]
    origin=(events.HERE/'EventPosition.java').read_text()
    hook='        EventRoom room=new EventRoom();'
    assert origin.count(hook)==1
    restore='''        AbstractDungeon.currMapNode=AbstractDungeon.map.get(stats.get(11).getAsInt()).get(stats.get(10).getAsInt());
        AbstractDungeon.currMapNode.taken=true;
        AbstractDungeon.firstRoomChosen=true;
        JsonArray relic=cfg.getAsJsonArray("relic_rng");
        AbstractDungeon.relicRng=new Random(1L);
        AbstractDungeon.relicRng.random.setState(Long.parseUnsignedLong(relic.get(0).getAsString()),Long.parseUnsignedLong(relic.get(1).getAsString()));
        AbstractDungeon.relicRng.counter=relic.get(2).getAsInt();
        JsonObject pools=cfg.getAsJsonObject("pools");
'''
    for key in pools:
        name='AbstractDungeon.'+key+'RelicPool'
        restore+=f'        {name}.clear(); for(JsonElement id:pools.getAsJsonArray("{key}")){name}.add(id.getAsString());\n'
    with TemporaryDirectory() as tmp:
        java=Path(tmp)/'EventPosition.java';java.write_text(origin.replace(hook,restore+hook))
        result=live.run(job['seed'],f'big-fish-{i}',[java],capture.HERE/'fish_peer.py',prepare)
    result.update(start=cfg,source_case=capture.campaign.sha(capture.HERE/f'CASE_{i}.json'),peer=capture.campaign.sha(capture.HERE/'fish_peer.py'))
    capture.campaign.write(capture.HERE/f'FISH_MAPPED_{i}.json',result)
    print(i,result['rows'][-1]['screen'],result['rows'][1]['relics'],flush=True)

if __name__=='__main__':
    import sys
    for i in sys.argv[1:]:run(int(i))
