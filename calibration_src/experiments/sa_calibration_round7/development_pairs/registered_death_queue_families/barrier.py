"""Original damage clears block on lethal HP loss and pending gains skip dying bodies."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...death_family import session as battle
from ..registered_enemy_exits import session as original_curl
from ...death_family.thief_rewards.observation.build import build

@lru_cache
def editor():
    with TemporaryDirectory() as t:return build(t,Path(__file__).with_name('settle.cpp'),'_r7_dying_actor_block')

def ordinary(world):
    return (world['in_battle'] and world['undecided'] and not world['over'] and world['input']==1 and
            not any(world[k] for k in ('queue','card_queue','turn_ended','end_queued')) and
            list(world['physical_order'])==list(range(len(world['rows']))) and
            not any(m[k] for m in world['rows'] for k in ('escaping','will_escape','half_dead')))

def gone(before,world,step):
    if before is None or world['steps']!=step or before['steps']+1!=step or not ordinary(world) or world['alive']>=before['alive']:return ()
    if [(m['id'],m['max']) for m in before['rows']]!=[(m['id'],m['max']) for m in world['rows']]:return ()
    result=[]
    for i,(was,now) in enumerate(zip(before['rows'],world['rows'])):
        if (was['targetable'] and was['hp']>0 and not now['targetable'] and now['hp']==0 and now['block']>0
                and (was['block']>0 or was['powers'].get('CURL_UP',0)>0)):
            result.append((i,battle.MONSTERS[now['id']]+1,now['max'],now['block']))
    return tuple(result)

def install(engine):
    source=engine._source
    if getattr(source,'_registered_dying_block',False):return engine
    previous=source.step;capture=source._capture;sample=None
    def step(action,*,frame_id):
        nonlocal sample
        with source._lock:
            sample=None
            current=source._current
            if current is not None and current.frame_id==frame_id and current.raw_base[5:8]==(20,9,1):
                raw=battle.r3.ordinary.rows(current.raw_base)
                if any(m[6] and (m[3]>0 or m[battle.STATUS['CURL_UP']]>0) for m in raw):
                    w=battle.r3.ordinary.observer().inspect(source._env)
                    if ordinary(w) and w['steps']==current.engine_steps:
                        delegated={r[0] for r in original_curl.candidates(current.raw_base,action)} if getattr(source,'_registered_death_curl',False) else set()
                        sample=(w,delegated)
            try:return previous(action,frame_id=frame_id)
            finally:sample=None
    def inspected():
        nonlocal sample
        before,sample=sample,None
        if before is not None and source._env.steps==before[0]['steps']+1 and not source._env.done:
            w=battle.r3.ordinary.observer().inspect(source._env)
            rows=tuple(r for r in gone(before[0],w,source._env.steps) if r[0] not in before[1])
            if rows and not editor().finish(source._env,source._env.steps,rows):raise RuntimeError('Lethal block changed between measurement and settlement')
        return capture()
    source.step=step;source._capture=inspected;source._registered_dying_block=True
    return engine
