from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL
from ...ordinary_pairs.brew.session import START
from ...bonfire_offerings import Session as Projected

WIRE=next(w for w,n in POT.items() if n=='BLESSING_OF_THE_FORGE')
UPGRADE=WIRE*6
HEAL=UPGRADE+1
@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as tmp:return belt.build(tmp,Path(__file__).with_name('queue.cpp'),'_r7_toy_forge_queue')

def position(e,f):
    if f.done or f.page!='DELEGATED' or f.action_gaps!=(belt.GAP,):return None
    r=e._raw;v=f.state.vector
    if (r is None or r is not e._source._current or r.engine_steps!=f.engine_steps or r.engine_steps!=e._source._env.steps
            or r.packet_sha256!=r.choice_metadata['packet_sha256'] or not r.hand_order.active or v[16:22]!=r.raw_base[16:22]):return None
    meta=r.choice_metadata['selection'];order=r.hand_order
    if (meta['task_name']!='DISCARD' or not meta['multi_task'] or meta['pick_count']!=1 or not meta['combat_select_active']
            or meta['input_state']!=2 or meta['can_pick_zero'] or meta['can_pick_any_number'] or len(order.selected)>1
            or tuple(meta['selected_original_slots_in_order'])!=order.selected or len(order.all)!=len(set(order.all))):return None
    if {REL.get(w) for w in v[32:112:2] if w}!={'RING_OF_THE_SNAKE','TOY_ORNITHOPTER'}:return None
    slots=[i for i in range(int(v[16])) if v[17+i]]
    if len(slots)!=1 or v[17+slots[0]]!=WIRE:return None
    j=slots[0]
    if {a for a in range(70,110) if f.supported_actions[a]}!={105+j}:return None
    return j if reader().allowed(e._source._env,f.engine_steps,j,False) else None

class Public(Projected):
    def project(self,f):
        e=self.engine;self.slot=position(e,f)
        if self.slot is not None:
            bits=tuple(bit or a==70+self.slot for a,bit in enumerate(f.supported_actions))
            f=replace(f,supported_actions=bits,policy_mask=bits,action_gaps=())
        if getattr(self,'used',False) and not f.done and f.state.vector[7]:
            values=list(f.state.vector)
            for j,code in enumerate(reader().queue(e._source._env),START):
                if not code:continue
                if values[j]:raise InterfaceMismatch('Multiple effects occupy the same queue slot')
                values[j]=code
            f=replace(f,state=replace(f.state,vector=tuple(values)))
        self.public=f
        return f
    def reset(self,*args,**kwargs):
        self.used=False
        return super().reset(*args,**kwargs)
    def reset_fixture(self,*args,**kwargs):
        self.used=False
        return super().reset_fixture(*args,**kwargs)
    def real_action_mask(self,*,frame_id):
        if frame_id!=self.public.frame_id:raise StaleFrameError('Stale Forge selection')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kwargs):
        with self._lock:
            if self.slot is None or isinstance(a,bool) or not isinstance(a,Integral) or a!=70+self.slot:
                return super().step(a,frame_id=frame_id,action_version=action_version,**kwargs)
            f=self.public;e=self.engine;j=self.slot;env=e._source._env
            if f.frame_id!=frame_id:raise StaleFrameError('The original hand selection changed')
            if f.action_version!=action_version:raise InterfaceMismatch('Unexpected action version')
            clone=env.clone();reader().settle(clone,f.engine_steps,j,False)
            order=e._raw.hand_order
            after=self.delegate.step(105+j,frame_id=frame_id,action_version=action_version,**kwargs)
            if after.engine_steps!=f.engine_steps+1 or after.page!=f.page or after.state.vector[17+j] or e._raw.hand_order!=order:
                raise InterfaceMismatch('Consuming the bottle disturbed the pending card choice')
            reader().settle(env,after.engine_steps,j,True)
            if tuple(clone.observe())!=tuple(env.observe()) or reader().queue(clone)!=reader().queue(env):
                raise InterfaceMismatch('Queued effects differ from the independent physical drink')
            self.used=True
            return self.project(after)
