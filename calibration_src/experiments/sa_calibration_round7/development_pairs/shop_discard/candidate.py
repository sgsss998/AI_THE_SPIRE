"""Compose the shop receipt without changing state or action dimensions."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...opening_inventory import version
from ...bonfire_offerings import Session as Projected
from .session import install

TAG='+verified-full-shop-belt-discard-v1'
def trim(f):
    if f.state.state_version.count(TAG)!=1:raise ValueError('Wrong shop discard state')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))

def wrap(parent):
    def make_engine(**kwargs):return install(parent.make_engine(**kwargs))
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=install(engine) if engine is not None else make_engine()
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,
            ('development_pairs/shop_discard/session.py','development_pairs/shop_discard/candidate.py','development_pairs/shop_discard/edition.py'))
    def audit_transition(b,a,f):return parent.checks.audit_transition(trim(b),a,trim(f))
    return SimpleNamespace(__name__=parent.__name__+'.shop_discard',__file__=__file__,make_engine=make_engine,make_session=make_session,interface_signature=signature,
        checks=SimpleNamespace(audit_transition=audit_transition,audit_frame=lambda f:parent.checks.audit_frame(trim(f))))
