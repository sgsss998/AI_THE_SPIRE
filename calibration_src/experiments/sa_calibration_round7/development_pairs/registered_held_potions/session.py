from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from numbers import Integral
from ...selection_inventory.belt import build
from ...selection_inventory.card_potions.session import POT

@lru_cache
def kernel():
    with TemporaryDirectory() as temp:return build(temp,Path(__file__).with_name('queue.cpp'),'_r7_registered_held_potion_ring')

def request(e,f,a,frame_id,version):
    if not f or f.done or f.frame_id!=frame_id or f.action_version!=version or isinstance(a,bool) or not isinstance(a,Integral) or not 70<=a<75:return None
    raw=e._raw;slot=a-70
    if (not f.supported_actions[a] or raw is not e._source._current or f.engine_steps!=raw.engine_steps or
            f.state.vector[7]!=1 or f.state.vector[905]!=2 or raw.raw_base[905]!=2 or slot>=int(raw.raw_base[16])):return None
    wire=int(raw.raw_base[17+slot])
    if POT.get(wire) not in ('SKILL_POTION','SWIFT_POTION') or f.state.vector[17+slot]!=wire:return None
    return slot,wire

def install(e):
    if getattr(e,'_registered_potion_ring',False):return e
    old=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;found=request(e,f,a,frame_id,action_version)
            if found:kernel().normalize(e._source._env,f.engine_steps,*found)
            return old(a,frame_id=frame_id,action_version=action_version)
    e.step=advance;e._registered_potion_ring=True;return e

def project(f,e):return f
