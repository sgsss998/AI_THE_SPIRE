from dataclasses import replace
from functools import lru_cache
from tempfile import TemporaryDirectory
from uuid import uuid4
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ....liquid_memories.single import session as single
from ....selection_inventory import belt
from . import souls

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return belt.build(tmp,souls.HERE/'drink.cpp','_r7_bark_hand_memories')

class Board:
    def __init__(self,e):
        self.engine=e;self.clear()
        old=e.step
        def request(a,*,frame_id,action_version):
            if self.grid is not None:
                return self.commit(a,frame_id,action_version)
            f=old(a,frame_id=frame_id,action_version=action_version)
            if self.origin is None or a!=172 or f.done or not f.state.vector[7]:return f
            raw=e._raw;env=e._source._env
            if raw is not e._source._current or raw.engine_steps!=f.engine_steps or env.steps!=f.engine_steps:return f
            meta=raw.choice_metadata;sel=meta['selection']
            if (meta['packet_sha256']!=raw.packet_sha256 or not sel['combat_select_active'] or sel['task_name']!='LIQUID_MEMORIES_POTION'
                    or sel['pick_count']!=2 or sel['multi_task'] or sel['input_state']!=2 or any(f.supported_actions)):return f
            h,p=single.objects(env)
            before,spent,picked=self.origin
            newly=souls.from_append(before,p)
            if newly!=(picked,spent) or len(h)>8 or not 3<=len(p)<=60 or len({x[1] for x in h+p})!=len(h)+len(p):
                raise InterfaceMismatch('Double Liquid is missing the just-discarded and played occurrences')
            choices=meta['choices']
            if (len(p)!=len(choices) or {i for i,bit in enumerate(raw.backend_mask) if bit}!=set(range(81,81+len(p)))):
                raise InterfaceMismatch('Discard rows no longer expose the original choices')
            for i,(row,card) in enumerate(zip(choices,p)):
                ref=row['source_ref']
                if (row['kind_name']!='CARD' or row['slot']!=i or not row['legal'] or not row['described']
                        or ref['container']!='bc.cards.discardPile' or ref['public_slot']!=i or row['card_identity']['observation_id']!=card[0]
                        or row['parameters'][:2]!=(card[0],card[2]) or not env.is_valid(81+i)):
                    raise InterfaceMismatch('Discard choice does not refer to this occurrence')
            self.grid=(raw,h,p);self.pending=newly
            bits=tuple(110<=i<110+len(p) for i in range(len(f.supported_actions)))
            e._current=replace(f,page=single.PAGE,frame_id=uuid4().hex,supported_actions=bits,policy_mask=bits,action_gaps=())
            return e._current
        e.step=request

    def clear(self):
        self.grid=None;self.first=-1;self.pending=();self.origin=None

    def commit(self,a,frame_id,action_version):
        e=self.engine;env=e._source._env
        raw,h,p=self.grid;f=e._current
        if (f is None or frame_id!=f.frame_id or f.action_version!=action_version or e._raw is not raw or e._source._current is not raw or
                raw.engine_steps!=env.steps or single.objects(env)!=(h,p)):raise StaleFrameError('Expired double-card decision')
        second=a-110
        if not 0<=self.first<len(p) or not 0<=second<len(p) or self.first==second:raise UnverifiedSemanticsError('Expected two different discards')
        first=self.first
        reader().commit(env,raw.engine_steps,first,second,p[first][1],p[second][1])
        new_hand,discard=single.objects(env)
        wanted=(p[first],p[second])
        zero=tuple((*c[:4],min(c[4],0),*c[5:]) for c in wanted)
        if new_hand!=h+zero or discard!=tuple(c for j,c in enumerate(p) if j not in (first,second)):
            raise InterfaceMismatch('Double-memory cards, order or temporary cost changed')
        souls.restore_returned(env,env.steps,self.pending,new_hand[-2:])
        self.clear()
        e._current=None
        _,out=e._refresh(raw,81+second)
        return out
