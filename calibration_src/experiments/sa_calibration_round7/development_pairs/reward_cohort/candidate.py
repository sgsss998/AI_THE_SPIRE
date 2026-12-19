"""Keep the tested reward bindings isolated from earlier versions and the shop process."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from . import session

TAG='+wheel-and-linked-chest-relic-receipts-v1'
SOURCES=('development_pairs/reward_cohort/session.py','development_pairs/reward_cohort/candidate.py')
def wrap(parent):
    def make_engine(**options):
        return session.install(parent.make_engine(**options))
    class Public(Projected):
        def project(self,f):
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=engine if engine is not None else make_engine()
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.verified_wheel_chest_relics',make_engine=make_engine,make_session=make_session,interface_signature=signature,checks=parent.checks)
