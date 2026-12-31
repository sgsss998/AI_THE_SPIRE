from dataclasses import replace
from functools import lru_cache
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ..hexaghost_terminal import core_entry as parent
from . import session
TAG='+r7-live-masked-bandits-v1'
checks=parent.checks
make_engine=parent.make_engine
class Public(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=engine if engine is not None else make_engine()
    return Public(session.attach(parent.make_session(e)),e)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,tuple('development_pairs/masked_bandits/'+n for n in ('session.py','core_entry.py')))
