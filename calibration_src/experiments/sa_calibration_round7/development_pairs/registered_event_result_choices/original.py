"""Restore the historical inventory, map node and original RNG streams and let the retail event award its own items."""
from functools import lru_cache
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import core_pools
from ..floor_ten_shop import position as shop
from ..event_deck_selection import live,original as events
from ..registered_permanent_grids import astrolabe_original as astro
from . import source

@lru_cache
def inventory():
    with TemporaryDirectory() as d:return shop.build(d,shop.source.HERE/'shop_state.cpp','_r7_first_shard_shop')

def run(i,mode):
    path=source.HERE/f'ORIGINAL_{i}_{mode}.json'
    if path.exists():return
    c=source.files.read(source.HERE/f'CASE_{i}.json');e,s,f=source.c.replay(source.parent,c['job'],c['prefix'][:-1]);v=e._raw.raw_base;b=c['before'];fish=c['event']=='BIG_FISH'
    assert source.c.snapshot(e,f)['packet']==b['packet']
    data=inventory().snapshot(e._source._env);names=core_pools()[0]
    pools={key:[names[shop.source.REL[h]] for h in data[key]] for key in ('common','uncommon','rare','shop')};m=astro.observer().audit(e._source._env)
    held=[[astro.equipment.relic_class(n),ct] for n,ct in b['relics']];held_map=dict(held);slots=[j for j,v in enumerate(b['belt']) if v]
    if mode=='drop' and not slots:return
    name='Big Fish' if fish else 'World of Goop'
    cfg=dict(seed=str(c['job']['seed']),stats=list(v[:26]),keys=list(v[12:15]),deck=b['deck'],held=held,belt=b['belt'],refs=list(f.state.vector[3115:3118]),rng=list(astro.words(m['all_rng'][6])),
             event='exordium.BigFish' if fish else 'exordium.GoopPuddle',name=name,option=c['prefix'][-1]-110,pools=pools,relic_rng=list(data['relic']),
             drop=slots[0] if mode=='drop' else None,min_deck=len(b['deck'])+int(fish and held_map.get('Omamori',0)<=1))
    j=(events.HERE/'EventPosition.java').read_text();pivot='        EventRoom room=new EventRoom();';assert j.count(pivot)==1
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
        dst=f'AbstractDungeon.{key}RelicPool';restore+=f'        {dst}.clear(); for(JsonElement id:pools.getAsJsonArray("{key}")){dst}.add(id.getAsString());\n'
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.eventcards='+str(root/'plan')]
    with TemporaryDirectory() as d:
        java=Path(d)/'EventPosition.java';java.write_text(j.replace(pivot,restore+pivot))
        result=live.run(c['job']['seed'],f'event-outcome-{i}-{mode}',[java],source.HERE/'peer.py',prepare)
    result.pop('last',None);result.update(case=source.files.sha(source.HERE/f'CASE_{i}.json'),index=i,mode=mode,peer=source.files.sha(source.HERE/'peer.py'),start=cfg)
    source.files.write(path,result);print(i,mode,result['rows'][-1]['screen'],flush=True)
if __name__=='__main__':
    ids=list(map(int,sys.argv[1:])) if sys.argv[1:] else [r['index'] for r in source.cases()]
    for i in ids:
        for mode in ('keep','drop'):run(i,mode)
