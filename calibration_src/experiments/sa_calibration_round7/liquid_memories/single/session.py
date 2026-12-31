"""Choose one actual discard card to return to the hand with Liquid Memories."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from silent_env.observation import schema
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import UnverifiedSemanticsError,StaleFrameError
from ...death_family.thief_rewards.observation.build import build

IDS=schema()['enums']
POTION=IDS['Potion']['LIQUID_MEMORIES']+1
BARK=IDS['RelicId']['SACRED_BARK']+1
PAGE='LIQUID_MEMORIES_DISCARD'


@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,Path(__file__).with_name('physical.cpp'),'_r7_single_memory')


def objects(env):
    return tuple(tuple(tuple(x) for x in pile) for pile in reader().piles(env,env.steps))


def eligible(e,before,aid,f):
    if before is None or f.page!='DELEGATED' or f.done or before.done or before.page!='DELEGATED':return None
    a,v=before.state.vector,f.state.vector
    if (not 70<=aid<75 or aid-70>=a[16] or a[17+aid-70]!=POTION or v[17+aid-70] or BARK in v[32:112:2]
            or a[3:8]!=v[3:8] or v[5:8]!=(20,9,1) or a[16]!=v[16] or f.engine_steps!=before.engine_steps+1
            or not before.supported_actions[aid] or any(f.supported_actions)):return None
    if any(a[17+i]!=v[17+i] for i in range(int(v[16])) if i!=aid-70):return None
    raw=e._source._current;env=e._source._env
    if raw is not e._raw or raw.engine_steps!=f.engine_steps or raw.engine_steps!=env.steps:return None
    meta=raw.choice_metadata;sel=meta['selection']
    if (meta['packet_sha256']!=raw.packet_sha256 or sel['task_name']!='LIQUID_MEMORIES_POTION'
            or sel['pick_count']!=1 or sel['input_state']!=2 or not sel['combat_select_active'] or sel['multi_task']
            or sel['can_pick_zero'] or sel['can_pick_any_number'] or raw.hand_order.active or raw.bindings):return None
    hand,pile=objects(env);n=len(pile);choices=meta['choices']
    if (not 2<=n<=60 or len(hand)>=10 or len(choices)!=n or len({x[1] for x in hand+pile})!=len(hand)+n
            or {i for i,b in enumerate(raw.backend_mask) if b}!=set(range(81,81+n))):return None
    for i,(r,c) in enumerate(zip(choices,pile)):
        ref=r['source_ref'];k=322+6*i
        if (r['kind_name']!='CARD' or not r['legal'] or not r['described'] or r['slot']!=i or r['sim_action']!=81+i
                or ref['container']!='bc.cards.discardPile' or ref['public_slot']!=i or ref['base_offset']!=k
                or r['card_identity']['observation_id']!=c[0] or r['parameters'][:2]!=(c[0],c[2])
                or v[k:k+6]!=(1,c[0],c[2],0,0,1) or not env.is_valid(81+i)):return None
    return raw,hand,pile


class SingleMemoryMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            before=self._current
            if before is not None and before.page==PAGE:
                raw,hand,pile=self._single_memory
                env=self._source._env
                if (frame_id!=before.frame_id or self._raw is not raw or self._source._current is not raw or
                        env.steps!=raw.engine_steps or objects(env)!=(hand,pile)):raise StaleFrameError('Discard pile changed')
                if action_version!=before.action_version:raise InterfaceMismatch('Wrong action version')
                if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 110<=action_id<110+len(pile):
                    raise UnverifiedSemanticsError('No such discard card')
                i=int(action_id)-110;eid=81+i;wanted=pile[i]
                self._current=None;self._single_memory=None
                if not env.is_valid(eid) or not env.step(eid) or env.steps!=raw.engine_steps+1:raise InterfaceMismatch('Selection did not execute once')
                new,g=self._refresh(raw,eid)
                after,discard=objects(env);received=after[-1]
                expect=(*wanted[:4],min(wanted[4],0),*wanted[5:])
                if after!=hand+(expect,) or discard!=pile[:i]+pile[i+1:]:
                    raise InterfaceMismatch('Wrong card instance, remaining discard order, or temporary cost')
                return g
            post=super().step(action_id,frame_id=frame_id,action_version=action_version)
            offer=eligible(self,before,action_id,post)
            if offer is None:return post
            self._single_memory=offer
            _,_,pile=offer
            bits=tuple(110<=j<110+len(pile) for j in range(len(post.supported_actions)))
            gaps=('remaining_grid_inventory_actions_unverified',) if any(post.state.vector[17:22]) else ()
            self._current=replace(post,page=PAGE,frame_id=str(uuid4()),policy_mask=None if gaps else bits,supported_actions=bits,action_gaps=gaps)
            return self._current
