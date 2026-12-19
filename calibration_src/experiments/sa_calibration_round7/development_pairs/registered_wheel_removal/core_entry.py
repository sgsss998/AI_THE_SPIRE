from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..registered_boss_relic_offers import core_entry as parent
from . import session

TAG='+physical-wheel-removal-and-preview-v1'
FILES=tuple('development_pairs/registered_wheel_removal/'+n for n in ('core_entry.py','session.py','phase.cpp','panache_entry.py')) + ('development_pairs/event_deck_selection/session.py','deep_events/wheel_relics/session.py')

def wrap(base):
    def make_engine(**kwargs):return session.install(base.make_engine(**kwargs))
    class Public(Session):
        def project(self,f):
            self._under=f;self._stage=session.present(f,self.engine)
            shown=session.phase(f,self._stage) if self._stage>=0 else f
            self._shown=replace(shown,state=replace(shown.state,state_version=shown.state.state_version+TAG))
            return self._shown
        def step(self,a,*,frame_id,action_version,**kwargs):
            with self._lock:
                if getattr(self,'_stage',-1)<0:return super().step(a,frame_id=frame_id,action_version=action_version,**kwargs)
                from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
                from silent_env.interface import InterfaceMismatch
                from numbers import Integral
                from uuid import uuid4
                if frame_id!=self._shown.frame_id:raise StaleFrameError('Expired wheel decision')
                if action_version!=self._shown.action_version:raise InterfaceMismatch('Wrong wheel action coordinates')
                if isinstance(a,bool) or not isinstance(a,Integral) or a!=110:raise UnverifiedSemanticsError('Only the displayed wheel option is available')
                if self._stage==0:
                    self._stage=1;self._shown=replace(session.phase(self._shown,1),frame_id=str(uuid4()));return self._shown
                return self.project(self.delegate.step(a,frame_id=self._under.frame_id,action_version=action_version,**kwargs))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(base.make_session(e),e)
    def strip(f):
        name=f.state.state_version
        if name.count(TAG)!=1:raise ValueError('Unexpected wheel removal interface')
        return replace(f,state=replace(f.state,state_version=name.replace(TAG,'')))
    @lru_cache
    def signature():return version(base.interface_signature(),make_session,TAG,FILES)
    def frame(f):return base.checks.audit_frame(strip(f))
    def transition(b,a,f):return base.checks.audit_transition(strip(b),a,strip(f))
    return SimpleNamespace(__name__=__name__,__file__=__file__,make_engine=make_engine,make_session=make_session,interface_signature=signature,
                           checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
