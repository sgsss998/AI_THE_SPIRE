from dataclasses import replace
from functools import lru_cache
from ....bonfire_offerings import Session as Projected
from ....opening_inventory import version
from .. import core_entry as parent
from . import session
TAG='+r7-masked-bandits-event-rewards-v1'
checks=parent.checks
class Public(Projected):
    def project(self,f):
        f=session.project(f,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_engine(**kw):return session.install(parent.make_engine(**kw))
def make_session(engine=None):
    e=make_engine() if engine is None else session.install(engine)
    return Public(parent.make_session(e),e)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,tuple('development_pairs/masked_bandits/loot/'+n for n in ('session.py','core_entry.py')))
