"""Attach the independently checked last-charge rule before the model's coordinate projections."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from . import chest_rule

TAG='+physical-final-matryoshka-rewards-v2'
def wrap(parent):
    def make_engine(**options):return chest_rule.install(parent.make_engine(**options))
    class Public(Session):
        def project(self,f):
            f=chest_rule.project(f,self.engine)
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else chest_rule.install(engine)
        return Public(parent.make_session(e),e)
    def strip(f):
        if f.state.state_version.count(TAG)!=1:raise ValueError('Wrong last-charge reward version')
        return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,tuple(
            'development_pairs/joint_reward_stops/'+n for n in ('chest_candidate.py','chest_rule.py')))
    checks=SimpleNamespace(audit_frame=lambda f:parent.checks.audit_frame(strip(f)),
        audit_transition=lambda b,a,f:parent.checks.audit_transition(strip(b),a,strip(f)))
    return SimpleNamespace(__name__=parent.__name__+'.final_charge',__file__=__file__,make_engine=make_engine,
        make_session=make_session,interface_signature=signature,checks=checks)
