"""Install all confirmed discovery and reward rules before projecting the 3,430-field state."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..louse_eviscerate import core_entry as louse
from ..discovery_boss_healing import core_entry as healing
from ..bowl_doll_followups import candidate as bowl
from ..library_egg_belt import candidate as library

healed=healing.wrap(louse)
healed.__name__=__name__+'.verified_healing'
base=library.wrap(bowl.wrap(healed))
TAG='+joined-discovery-boss-library-endgame-v1'
SOURCES=tuple('development_pairs/casualty_and_endgame/'+n for n in ('core_entry.py','panache_entry.py'))+tuple(
    'development_pairs/three_key_endgame/'+n for n in ('terminal.py','belt.py','dream.py'))
make_engine=base.make_engine

def old(f):
    if f.state.state_version.count(TAG)!=1:raise ValueError('Unknown merged discovery release')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))

class Public(Session):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Public(base.make_session(e),e)

def audit(f):return base.checks.audit_frame(old(f))
def transition(b,a,f):return base.checks.audit_transition(old(b),a,old(f))
checks=SimpleNamespace(audit_frame=audit,audit_transition=transition)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,SOURCES)
