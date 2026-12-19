from dataclasses import replace
from functools import lru_cache
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ..combined_combat_belts import core_entry as parent
from . import session
TAG='+r7-hexaghost-sear-terminal-v1'
checks=parent.checks
class Public(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_engine(**kw):return session.install(parent.make_engine(**kw))
def make_session(engine=None):
    e=engine if engine is not None else make_engine()
    if not getattr(e,'_sear_terminal_installed',False):session.install(e)
    return Public(parent.make_session(e),e)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,tuple('development_pairs/hexaghost_terminal/'+n for n in ('terminal.cpp','session.py','core_entry.py')))
