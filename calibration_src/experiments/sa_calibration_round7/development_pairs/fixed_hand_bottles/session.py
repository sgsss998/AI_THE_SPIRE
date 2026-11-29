"""Reconcile deferred hand-potion actions with physical hand and monster slots."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...selection_inventory import belt
from ...ordinary_pairs.brew import session as brew
from ...shop_range.audit import POT,REL

@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as out:
        return belt.build(out,Path(__file__).with_name('queue.cpp'),'_r7_picker_bottle_queue')

def offers(e,f):
    r=e._raw
    if (f.done or f.page!='DELEGATED' or belt.GAP not in f.action_gaps or r is None or r is not e._source._current or
            e._source._env.steps!=f.engine_steps or r.engine_steps!=f.engine_steps or
            r.packet_sha256!=r.choice_metadata['packet_sha256'] or not r.hand_order.active):
        return None
    v=f.state.vector; meta=r.choice_metadata; selection=meta['selection']
    if (v[5:8]!=(20,9,1) or v[16]!=2 or v[16:22]!=r.raw_base[16:22] or
            not selection['combat_select_active'] or not selection['multi_task'] or selection['input_state']!=2 or
            tuple(selection['selected_original_slots_in_order'])!=r.hand_order.selected or
            len(meta['choices'])!=len(r.hand_order.selected)+len(r.hand_order.remaining)):return None
    names={j:POT.get(w) for j,w in enumerate(v[17:22]) if w}
    task=selection['task_name']
    relics={REL.get(k) for k in v[32:112:2] if k}
    if relics not in ({'RING_OF_THE_SNAKE'},{'TINY_HOUSE'}):return None
    rights={105+j for j in names};added=set()
    if len(names)==1:
        j,name=next(iter(names.items()))
        if (task,name) not in (('EXHAUST_MANY','GAMBLERS_BREW'),('RETAIN','REGEN_POTION')):return None
        if not f.supported_actions[105+j] or f.supported_actions[70+j]:return None
        if not reader().available(e._source._env,f.engine_steps,j,int(v[17+j]),len(meta['choices']),len(r.hand_order.selected)):return None
        added.add(70+j)
    elif (task=='DISCARD' and selection['pick_count']==1 and set(names.values())=={'ENTROPIC_BREW','POISON_POTION'}):
        poison=next(i for i,n in names.items() if n=='POISON_POTION')
        entropic=next(i for i,n in names.items() if n=='ENTROPIC_BREW')
        if v[993:1253]!=r.raw_base[993:1253]:return None
        alive=[i for i in range(5) if v[993+52*i]>0 and v[994+52*i]>0 and v[997+52*i:1000+52*i]==(0,0,1)]
        if len(alive)!=1 or sum(bool(v[993+52*i]) for i in range(5))!=1:return None
        try:before,actual,final=brew.reader().plan(e._source._env,f.engine_steps,entropic)
        except ValueError:return None
        if (list(actual),tuple(final))!=brew.forecast(before,2):return None
        rights.update((70+entropic,75+5*alive[0]+poison))
    else:return None
    if {i for i in range(70,110) if f.supported_actions[i]}!=rights:return None
    return added

class HandBottles:
    def project(self,frame):
        self.base=frame
        e=self.engine
        self.added=offers(e,frame)
        if self.added is not None:
            rights=tuple(on or i in self.added for i,on in enumerate(frame.supported_actions))
            gaps=tuple(g for g in frame.action_gaps if g!=belt.GAP)
            frame=replace(frame,supported_actions=rights,policy_mask=None if gaps else rights,action_gaps=gaps)
        if self.used and frame.state.vector[7] and not frame.done:
            values=list(frame.state.vector)
            for i,code in enumerate(reader().queue(e._source._env),brew.START):
                if code:
                    if values[i]:raise InterfaceMismatch('Two pending potion effects share one queue position')
                    values[i]=code
            frame=replace(frame,state=replace(frame.state,vector=tuple(values)))
        self.public=frame
        return frame
    def reset(self,*args,**kwargs):
        self.used=False
        return super().reset(*args,**kwargs)
    def reset_fixture(self,*args,**kwargs):
        self.used=False
        return super().reset_fixture(*args,**kwargs)
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired hand selection')
        return self.public.policy_mask
    def step(self,action,*,frame_id,action_version,**kw):
        with self._lock:
            if not self.added or isinstance(action,bool) or not isinstance(action,Integral) or action not in self.added:
                return super().step(action,frame_id=frame_id,action_version=action_version,**kw)
            f=self.public
            if frame_id!=f.frame_id:raise StaleFrameError('Expired hand selection')
            if action_version!=f.action_version or not f.supported_actions[action]:
                raise UnverifiedSemanticsError('Inapplicable hand potion')
            e=self.engine;r=e._raw
            slot=action-70
            count=len(r.choice_metadata['choices'])
            selected=len(r.hand_order.selected)
            result=self.delegate.step(105+slot,frame_id=frame_id,action_version=action_version,**kw)
            if result.engine_steps!=f.engine_steps+1 or result.page!=f.page or result.state.vector[17+slot] or e._raw.hand_order!=r.hand_order:
                raise InterfaceMismatch('Bottle consumption disturbed the physical hand selection')
            reader().settle(e._source._env,result.engine_steps,slot,int(f.state.vector[17+slot]),count,selected)
            self.used=True
            return self.project(result)
