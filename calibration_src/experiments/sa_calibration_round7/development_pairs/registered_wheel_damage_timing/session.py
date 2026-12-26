"""Expose the four original Wheel decisions, preserving the injury and discarding only the actual held potion."""
from dataclasses import dataclass, fields, replace
from experiments.reward_ui_adapter.model_env import ModelFrame
from numbers import Integral
from uuid import uuid4
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from experiments.policy_neow_cards.session import require
from ..registered_wheel_removal import session as wheel
from ...event_results.session import relic_id,relics
from ..elite_modifiers.paired_orders import POTIONS

RING=relic_id('RING_OF_THE_SNAKE')
LIQUID=next(i for i,s in POTIONS.items() if s=='LiquidMemories')
PAGES=('WHEEL_INJURY_PLAY','WHEEL_INJURY_SPIN','WHEEL_INJURY_PRIZE','WHEEL_INJURY_LEAVE')

def controls(frame):
    return {110}|{105+i for i,c in enumerate(frame.state.vector[17:19]) if c}

def eligible(e,f):
    if f.done or f.page!='DELEGATED' or e._raw is not e._source._current or e._raw.engine_steps!=f.engine_steps:return False
    v=f.state.vector
    if (v[4:10]!=(1,20,1,0,3,wheel.wheel.WHEEL) or v[322:328]!=(8,0,0,0,0,1)
            or v[16]!=2 or v[17] not in (0,LIQUID) or any(v[18:22]) or set(dict(relics(v)))!={RING}
            or v[0]<=int(v[1]*.15) or set(i for i,x in enumerate(f.supported_actions) if x)!=controls(f)
            or not any((b.policy_id,b.simulator_id,b.operation)==(110,81,'choose_event_option') for b in e._raw.bindings)):return False
    if tuple(wheel.probe().phase(e._source._env))!=(0,-1):return False
    before=words(e)
    return wheel.Sequence(before).integer(6)==5

def words(e):
    return tuple(wheel.wheel.words(wheel.wheel.observer().audit(e._source._env)['all_rng'][6]))

def shown(frame,start,stage):
    if stage==3:
        f=wheel.wheel.leave(frame,start)
        v=list(f.state.vector)
    else:
        f=frame;v=list(f.state.vector);v[2968:3114]=[2,stage]+[0]*144
        if stage==2:v[2970],v[2971]=1,int(v[1]*.15)
    mask=tuple(i in controls(frame) for i in range(len(f.supported_actions)))
    return replace(f,page=PAGES[stage],frame_id=str(uuid4()),state=replace(f.state,vector=tuple(v)),
                   supported_actions=mask,policy_mask=mask,action_gaps=())

@dataclass(frozen=True)
class WheelFrame(ModelFrame):
    wheel_parent:object=None
    wheel_offer:object=None
    wheel_stage:int=-1
    def __getattr__(self,name):
        if name.startswith('_') or name=='wheel_parent':raise AttributeError(name)
        return getattr(self.wheel_parent,name)

def public_class(base_public,tag):
    class Public(base_public):
        def mark(self,f):
            if self._stage>=0:
                f=WheelFrame(**{field.name:getattr(f,field.name) for field in fields(ModelFrame)},
                             wheel_parent=self._under,wheel_offer=self._start,wheel_stage=self._stage)
            self._shown=replace(f,state=replace(f.state,state_version=f.state.state_version+tag))
            return self._shown
        def project(self,f):
            self._under=f
            self._stage=0 if eligible(self.engine,f) else -1
            self._start=f if self._stage==0 else None
            return self.mark(shown(f,f,0) if self._stage==0 else f)
        def advance(self,action,version,kwargs):
            return self.delegate.step(action,frame_id=self._under.frame_id,action_version=version,**kwargs)
        def show(self):
            return self.mark(shown(self._under,self._start,self._stage))
        def step(self,action,*,frame_id,action_version,**kwargs):
            with self._lock:
                if getattr(self,'_stage',-1)<0:
                    return super().step(action,frame_id=frame_id,action_version=action_version,**kwargs)
                if frame_id!=self._shown.frame_id:raise StaleFrameError('The wheel has moved')
                if action_version!=self._shown.action_version:raise InterfaceMismatch('Wheel interface changed')
                if isinstance(action,bool) or not isinstance(action,Integral) or action not in controls(self._under):
                    raise UnverifiedSemanticsError('The wheel offers one option and the held discardable potion')
                before=self._under;v=before.state.vector
                if action!=110:
                    old=words(self.engine);self._under=self.advance(action,action_version,kwargs);w=self._under.state.vector
                    idx=17+action-105
                    require(w[:idx]==v[:idx] and w[idx]==0 and w[idx+1:26]==v[idx+1:26] and words(self.engine)==old,
                            'Discard affected the wheel or other supplies')
                    return self.show()
                if self._stage==3:return self.project(self._under)
                if self._stage==0:
                    self._stage=1
                    return self.show()
                self._under=self.advance(110,action_version,kwargs);w=self._under.state.vector
                if self._stage==1:
                    require(w[:26]==v[:26] and tuple(wheel.probe().phase(self.engine._source._env))==(1,5),
                            'Spin did not produce the physical damage prize')
                else:
                    require(w[0]==v[0]-int(v[1]*.15) and w[1:6]==v[1:6] and w[6]==5 and w[12:26]==v[12:26],
                            'Wheel injury did not settle to its physical map')
                self._stage+=1
                return self.show()
    return Public
