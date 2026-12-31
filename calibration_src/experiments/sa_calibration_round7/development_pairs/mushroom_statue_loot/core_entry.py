from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ..forge_with_ornithopter import core_entry as parent
from . import session

TAG='+mushroom-event-white-beast-v1'
FILES=tuple('development_pairs/mushroom_statue_loot/'+n for n in ('core_entry.py','session.py'))

def wrap(base):
    class Public(Projected):
        def project(self,f):
            f=session.project(f,self.engine)
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def strip(f):
        text=f.state.state_version
        if text.count(TAG)!=1:raise ValueError('Unknown mushroom event interface')
        return replace(f,state=replace(f.state,state_version=text.replace(TAG,'')))
    def make_engine(**kwargs):return session.install(base.make_engine(**kwargs))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(base.make_session(e),e)
    @lru_cache
    def signature():return version(base.interface_signature(),make_session,TAG,FILES)
    def frame(f):return base.checks.audit_frame(strip(f))
    def transition(b,a,f):return base.checks.audit_transition(strip(b),a,strip(f))
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=signature,
                           checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
