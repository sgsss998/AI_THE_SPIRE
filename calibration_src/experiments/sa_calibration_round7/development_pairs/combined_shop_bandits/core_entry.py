"""Add the shop and the two Act 2 bandit receipts before wrapping the 3430-field parent."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ..combined_hand_and_sear import core_entry as joint
from ..shop_discard import candidate as shop
from ..masked_bandits import session as combat
from ..masked_bandits.loot import session as loot

parent=shop.wrap(joint)
TAG='+verified-bandit-targets-and-event-loot-v1'

def trim(f):
    if f.state.state_version.count(TAG)!=1:raise ValueError('Unexpected bandit state registration')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))

def make_engine(**kwargs):return loot.install(parent.make_engine(**kwargs))
class Public(Projected):
    def project(self,f):
        f=loot.project(f,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    e=make_engine() if engine is None else loot.install(engine)
    return Public(combat.attach(parent.make_session(e)),e)

def audit_frame(f):return parent.checks.audit_frame(trim(f))
def audit_transition(b,a,f):return parent.checks.audit_transition(trim(b),a,trim(f))
checks=SimpleNamespace(audit_frame=audit_frame,audit_transition=audit_transition)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        'development_pairs/combined_shop_bandits/core_entry.py','development_pairs/masked_bandits/session.py','development_pairs/masked_bandits/loot/session.py'))
