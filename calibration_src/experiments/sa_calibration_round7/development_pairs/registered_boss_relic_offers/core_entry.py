from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..registered_stage_calibration import core_entry as parent
from . import session

TAG='+physical-boss-bell-multiple-rewards-v1'
FILES=tuple('development_pairs/registered_boss_relic_offers/'+n for n in ('core_entry.py','session.py','panache_entry.py')) + ('deep_state/historical_routes/current/bell/session.py',)

def wrap(base):
    def make_engine(**kwargs):return session.install(base.make_engine(**kwargs))
    class Public(Session):
        def project(self,f):
            f=session.project(f,self.engine)
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(base.make_session(e),e)
    def strip(f):
        name=f.state.state_version
        if name.count(TAG)!=1:raise ValueError('Unexpected physical Bell reward interface')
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
