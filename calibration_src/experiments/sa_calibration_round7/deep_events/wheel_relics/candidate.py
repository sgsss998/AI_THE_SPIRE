from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from numbers import Integral
from uuid import uuid4
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
from ..augmenter import candidate as base
from . import session
TAG='+wheel-physical-relic-v1'
SOURCES=('deep_events/wheel_relics/candidate.py','deep_events/wheel_relics/session.py','deep_events/wheel_relics/ALLOW.json')
def wrap(parent):
    def make_engine(*,neow_curse_timing='settled'):return session.install(parent.make_engine(neow_curse_timing=neow_curse_timing))
    class Public(Projection):
        def project(self,f):
            f=session.project(f,self.engine);self._original=f;self._stage=None
            receipt=session.reward(self.engine)
            self._reward_page=f.page=='COMBAT_REWARD' and isinstance(receipt,session.WheelPrize) and receipt.active
            mark=self.engine._wheel_mark()
            if session.wheel(f) and mark and mark.raw is self.engine._raw and mark.steps==f.engine_steps:
                self._stage=2;f=session.phase(f,2)
            elif session.supported_start(self.engine,f):
                self._stage=0;self._wheel_offer=f;f=session.phase(f,0)
            self._shown=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
            return self._shown
        def step(self,a,*,frame_id,action_version,**kwargs):
            with self._lock:
                if getattr(self,'_stage',None) is None:
                    reward=getattr(self,'_reward_page',False)
                    result=super().step(a,frame_id=frame_id,action_version=action_version,**kwargs)
                    if reward and a==171 and result.state.vector[6]==5 and getattr(self,'_wheel_offer',None) is not None:
                        self._shown=session.leave(result,self._wheel_offer)
                        self._stage=3
                        return self._shown
                    return result
                if self._shown.frame_id!=frame_id:raise StaleFrameError('Wheel menu changed')
                if self._shown.action_version!=action_version:raise InterfaceMismatch('Wheel action version changed')
                if isinstance(a,bool) or not isinstance(a,Integral) or a!=110 or not self._shown.supported_actions[a]:raise UnverifiedSemanticsError('This wheel has one current choice')
                if self._stage==3:return self.project(self._original)
                if self._stage==0:
                    self._stage=1;self._shown=replace(session.phase(self._shown,1),frame_id=str(uuid4()));return self._shown
                return self.project(self.delegate.step(a,frame_id=self._original.frame_id,action_version=action_version,**kwargs))
    def make_session(engine=None):
        e=engine if engine is not None else make_engine()
        return Public(parent.make_session(e),e)
    @lru_cache
    def interface_signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    from ...oracles import living_relics
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=interface_signature,checks=getattr(parent,'checks',living_relics))
edition=wrap(base)
make_engine,make_session,interface_signature,checks=edition.make_engine,edition.make_session,edition.interface_signature,edition.checks
