"""Install the two physical rules on the common 3430-field board, before unchanged wide-state projections."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...opening_inventory import version
from ...bonfire_offerings import Session
from ..natural_act_four import composition as late
from ..natural_act_four.collector_purse import session as purse

TAG='+original-collector-loot-and-resolved-cultist-blast-core-v1'
FILES=late.FILES+('development_pairs/registered_stage_calibration/late_rules.py',)
def wrap(parent):
    sig=parent.interface_signature()
    if (sig.observation_dimension,sig.actions)!=(3430,224):raise ValueError('Unexpected physical board geometry')
    def make_engine(**kwargs):return purse.install(parent.make_engine(**kwargs))
    class Public(Session):
        def project(self,f):
            fixed=purse.project(f,self.engine)
            return replace(fixed,state=replace(fixed.state,state_version=fixed.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else purse.install(engine)
        return Public(late.cultist_blast.install(parent.make_session(e)),e)
    def strip(f):
        name=f.state.state_version
        if name.count(TAG)!=1:raise ValueError('Missing physical Collector and Cultist rules')
        return replace(f,state=replace(f.state,state_version=name.replace(TAG,'')))
    @lru_cache
    def signature():return version(sig,make_session,TAG,FILES)
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=signature,
        checks=SimpleNamespace(audit_frame=lambda f:parent.checks.audit_frame(strip(f)),
                               audit_transition=lambda b,a,f:parent.checks.audit_transition(strip(b),a,strip(f))))
