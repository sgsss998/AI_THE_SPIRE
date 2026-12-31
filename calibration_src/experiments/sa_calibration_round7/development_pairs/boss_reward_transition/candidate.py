from functools import lru_cache
from dataclasses import replace
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from . import session
TAG='+boss-chest-entry-income-v1'
def wrap(parent):
    def make_engine(**options):return session.install(parent.make_engine(**options))
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,('development_pairs/boss_reward_transition/session.py','development_pairs/boss_reward_transition/candidate.py'))
    return SimpleNamespace(__name__=parent.__name__+'.chest_entry',make_engine=make_engine,make_session=make_session,interface_signature=signature,checks=parent.checks)
