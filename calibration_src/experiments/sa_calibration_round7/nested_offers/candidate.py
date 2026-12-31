from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from .. import library_and_designer as base
from ..bonfire_offerings import Session as Projected
from ..opening_inventory import version
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from . import session,audit
TAG='+nested-colorless-power-potion-v1'
def wrap(parent,checks=None):
    from ..oracles import living_relics
    checks=checks or getattr(parent,"checks",living_relics)
    def make_engine(*,neow_curse_timing='settled'):
        return session.install(parent.make_engine(neow_curse_timing=neow_curse_timing))
    class Public(Projected):
        def project(self,f):
            out=session.project(f,self.engine)
            self._nested_public=replace(out,state=replace(out.state,state_version=out.state.state_version+TAG))
            return self._nested_public
        def step(self,a,*,frame_id,action_version,**kw):
            with self._lock:
                f=getattr(self,'_nested_public',None);m=session.active(self.engine,f)
                if not m or m.stage!='available' or not isinstance(a,int) or a not in {b+j for b in (70,105) for j in m.slots}:
                    return super().step(a,frame_id=frame_id,action_version=action_version,**kw)
                if frame_id!=f.frame_id:raise StaleFrameError('Expired bonus-card offer')
                if not f.supported_actions[a] or action_version!=f.action_version:raise UnverifiedSemanticsError('Unavailable card-offer potion')
                self.engine._nested_input=(m.raw,a)
                try:return super().step(110,frame_id=frame_id,action_version=action_version,**kw)
                finally:self.engine._nested_input=None
    def make_session(engine=None):
        e=engine if engine is not None else make_engine()
        return Public(session.attach(parent.make_session(e),e),e)
    @lru_cache
    def interface_signature():return version(parent.interface_signature(),make_session,TAG,('nested_offers/candidate.py','nested_offers/session.py','nested_offers/audit.py'))
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=interface_signature,checks=audit.for_parent(checks))
edition=wrap(base)
make_engine,make_session,interface_signature=edition.make_engine,edition.make_session,edition.interface_signature

checks=edition.checks
