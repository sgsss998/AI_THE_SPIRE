"""Capture the actual pre-entry card/relic pools and seeded merchant generators."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import core_pools
from ..floor_ten_shop import position,source as store
from . import source

@lru_cache
def observer():
    with TemporaryDirectory() as folder:
        return position.build(folder,store.HERE/'shop_state.cpp','_r7_first_shard_shop')

def snapshot(env):
    ret=observer().snapshot(env);names=core_pools()[0]
    for key in ('common','uncommon','rare','shop'):
        ret[key]=[names[store.REL[i]] for i in ret[key]]
    for key in ('card','merchant','potion','relic'):
        a,b,n=ret[key];ret[key]=[str(int(a)%(1<<64)),str(int(b)%(1<<64)),n]
    return ret


def one(task):
    idx,job,prefix,partial,registered=task
    if partial['after']['page']!='SHOP_SCREEN':return
    floor=partial['after']['floor']
    e,controller,f=source.replay(source.edition,job,[])
    prev=None
    for pos,a in enumerate(prefix):
        if f.state.vector[6]==5:
            prev=dict(step=pos,window=store.observe(e,f),physical=snapshot(e._source._env))
        f=source.step(controller,f,a)
        if f.page=='SHOP_ROOM' and f.state.vector[3]==floor and prev:
            captured=dict(entry_action=a,before=prev,after=dict(window=store.observe(e,f),physical=snapshot(e._source._env)))
            prev=None;break
    else:raise ValueError(('Shop entrance missing',idx))
    assert captured['before']['step']==len(prefix)-2,(idx,len(prefix),captured['before']['step'])
    opened=source.step(controller,f,110)
    actual=store.observe(e,opened)
    assert actual['page']=='SHOP_SCREEN' and actual['mask']==partial['after']['legal']
    source.files.write(source.HERE/f'POSITION_{idx:04}.json',dict(index=idx,job=job,route=registered,entry=captured,shelf=actual))
    print(idx,captured['before']['step'],len(actual['offers']),flush=True)


if __name__=='__main__':
    import sys
    tasks=source.registered()
    if sys.argv[1:]:tasks=[t for t in tasks if t[0] in set(map(int,sys.argv[1:]))]
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,tasks))
