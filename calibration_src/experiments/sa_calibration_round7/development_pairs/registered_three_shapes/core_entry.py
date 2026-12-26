from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..registered_shrine_upgrade import core_entry as parent
from . import session

TAG='+registered-three-shapes-dome-turn-v1'
FILES=tuple('development_pairs/registered_three_shapes/'+k for k in ('core_entry.py','session.py','settle.cpp','physical.cpp','position.py','panache_entry.py'))+('death_family/session.py','combat_edges/last_stops/choices/session.py','shop_range/followup/effects.py')
def wrap(base):
    def make_engine(**kwargs):return session.install_engine(base.make_engine(**kwargs))
    class Public(Session):
        def project(self,f):
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install_engine(engine)
        return Public(session.install(base.make_session(e)),e)
    def strip(f):
        name=f.state.state_version
        if name.count(TAG)!=1:raise ValueError('Unexpected three-shapes turn rule')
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
