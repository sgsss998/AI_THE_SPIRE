"""Attach the original-game elite pickup rule before the model's coordinate projections."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from . import session

TAG='+incense-elite-pickup-v1'
def wrap(parent):
    def make_engine(**options):return session.install(parent.make_engine(**options))
    class Public(Session):
        def project(self,f):
            f=session.project(f,self.engine)
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(parent.make_session(e),e)
    def strip(f):
        if f.state.state_version.count(TAG)!=1:raise ValueError('Wrong elite Incense Burner reward version')
        return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,tuple(
            'development_pairs/incense_elite_reward/'+n for n in ('candidate.py','session.py')))
    checks=SimpleNamespace(audit_frame=lambda f:parent.checks.audit_frame(strip(f)),
        audit_transition=lambda b,a,f:parent.checks.audit_transition(strip(b),a,strip(f)))
    return SimpleNamespace(__name__=parent.__name__+'.incense_elite',__file__=__file__,make_engine=make_engine,
        make_session=make_session,interface_signature=signature,checks=checks)
