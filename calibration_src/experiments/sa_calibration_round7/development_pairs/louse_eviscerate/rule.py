"""Discard the pending Curl Up block when a three-hit Eviscerate kills an ordinary red louse."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..following_combat.session import CARDS
from ..gremlin_thieves.probe import FIELD
from ...death_family import session as fight
from ...death_family.thief_rewards.observation.build import build

@lru_cache
def physical():
    with TemporaryDirectory() as temp:
        return build(temp,Path(__file__).with_name('settle.cpp'),'_r7_louse_block')

def pending(v,action):
    if type(action) is not int or not 10<=action<30 or v[5:8]!=(20,9,1):return None
    pos,card=divmod(action-10,10)
    start=1253+6*card
    if v[start]!=CARDS['EVISCERATE']+1 or v[FIELD['status_weak']] or v[FIELD['status_strength']]:return None
    rows=fight.r3.ordinary.rows(v)
    if (any(any(row) for row in rows[2:]) or any(r[0]!=fight.MONSTERS['RED_LOUSE']+1 or not r[6] or r[1]<=0 for r in rows[:2])):
        return None
    old=rows[pos]
    stacks=old[fight.STATUS['CURL_UP']]
    damage=9 if v[start+1] else 7
    if (old[3] or not stacks or not damage<old[1]<=damage*3 or sum(1 for value in old[10:] if value)!=1):
        return None
    return pos,int(stacks),int(old[2])

def install(engine):
    src=engine._source
    if getattr(src,'_louse_block_bound',False):return engine
    parent_step=src.step
    parent_capture=src._capture
    token=None
    def step(action,*,frame_id):
        nonlocal token
        with src._lock:
            f=src._current
            if f is not None and f.frame_id==frame_id and type(action) is int and 10<=action<30:
                request=pending(f.raw_base,action)
                if request is not None:token=(f.engine_steps+1,request)
            try:return parent_step(action,frame_id=frame_id)
            finally:token=None
    def capture():
        nonlocal token
        ctx=token
        if ctx and ctx[0]==src._env.steps:
            token=None
            physical().settle(src._env,*ctx[1])
        return parent_capture()
    src.step=step
    src._capture=capture
    src._louse_block_bound=True
    return engine
