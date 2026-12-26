"""Opt-in A193 engine correction for the original Big Fish box; no result-page widening."""
from functools import lru_cache, wraps
from numbers import Integral
from pathlib import Path
from experiments.policy_event_integration.session import load_extension
from experiments.policy_neow_cards.session import require
from experiments.public_event_values.projection import IDS
from experiments.common_relic193.rules import relic_id
from silent_env.silent_a20 import PolicyEngine, make_session as base_session
from silent_env.runtime import StaleFrameError

HERE=Path(__file__).resolve().parent
BUILD=HERE/'build/76061f68-19c5-4434-9580-0304f25d71f1/BUILD.json'
PIN='eed702b8eb1e6c270058e205cb5d4214bd6fd0566d7c87cc6c2576e9e68e8227'

@lru_cache(maxsize=1)
def kernel():
    return load_extension(BUILD,PIN)

def box_offer(frame):
    v=frame.raw_base
    return (v[4:10]==(1,20,1,0,3,IDS['Big Fish']+1) and v[23]==1
            and v[32:34]==(relic_id('RING_OF_THE_SNAKE'),0) and not any(v[34:112]))

def bind_box(backing):
    source=backing._source
    require(source is backing._inner._core._session and source._current is None
            and not hasattr(source,'ordered_fish_bound'), 'Bind the box kernel before starting an unused session')
    previous=source.step
    @wraps(previous)
    def step(policy_id,*,frame_id):
        with source._lock:
            frame=source._current
            if (isinstance(policy_id,bool) or not isinstance(policy_id,Integral) or policy_id!=112
                    or frame is None or not box_offer(frame)):
                return previous(policy_id,frame_id=frame_id)
            if type(frame_id) is not str or frame_id!=frame.frame_id or source._env.steps!=frame.engine_steps:
                raise StaleFrameError('Stale Big Fish event decision')
            selected=[b for b in frame.bindings if b.policy_id==112]
            offer=frame.choice_metadata['selection']['reviewed_public_event']
            require(len(selected)==1 and (selected[0].simulator_id,selected[0].operation,selected[0].choice_row)==(83,'choose_event_option',2)
                    and frame.choice_metadata['packet_sha256']==frame.packet_sha256 and offer['event_id']==IDS['Big Fish']
                    and offer['phase']==0 and tuple(offer['choice_slots'])==(0,1,2) and frame.backend_mask[83]
                    and source._env.is_valid(83) and frame.raw_base[334:340]==(8,2,0,0,0,1)
                    and all(getattr(source,flag) is None for flag in ('commit','grid_page','shop_grid','previous_origin')),
                    'Missing current event identity, option or original physical action')
            compiled=kernel()
            source._current=None
            require(compiled.choose_box(source._env,frame.engine_steps) and source._env.steps==frame.engine_steps+1,
                    'The verified box did not consume one real environment step')
            return source._capture()
    source.ordered_fish_original_step=previous
    source.step=step
    source.ordered_fish_bound=True
    return backing

class KernelEngine(PolicyEngine):
    def __init__(self):
        super().__init__()
        if not getattr(self._source,'ordered_fish_bound',False):
            bind_box(self)

from silent_env.resource_event_setup import CurrentEventSetup
from .result import BoxResultMixin

class BoxSetup(BoxResultMixin,CurrentEventSetup):
    pass

class BoxEngine(KernelEngine):
    setup_class=BoxSetup

def make_session(backing=None):
    if backing is None:
        backing=BoxEngine()
    elif not getattr(backing._source,'ordered_fish_bound',False):
        bind_box(backing)
    return base_session(backing)
