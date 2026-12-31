"""Compose a checked card-offer menu before the existing 3652-field projections."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ...late_shops.courier.training import candidate as courier
from ...ordinary_pairs.reward_inventory.map_return.integration import compose as maps
from ...deep_state.historical_routes.current.build_paths.panache.wide import compose as panache
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import edition as instances
from ..combined_shop_bandits import core_entry as parent
from . import session

TAG='+ordinary-casualty-card-offers-v1'
def trim(f):
    if f.state.state_version.count(TAG)!=1:raise ValueError('Unknown discovery state version')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))

def wrap(base):
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=base.make_engine() if engine is None else engine
        return Public(session.attach(base.make_session(e)),e)
    @lru_cache
    def signature():
        return version(base.interface_signature(),make_session,TAG,
            tuple('development_pairs/discovery_after_casualty/'+n for n in ('session.py','edition.py')))
    def transition(b,a,f):return base.checks.audit_transition(trim(b),a,trim(f))
    return SimpleNamespace(__name__=base.__name__+'.discovery',__file__=__file__,make_engine=base.make_engine,
        make_session=make_session,interface_signature=signature,checks=SimpleNamespace(
            audit_frame=lambda f:base.checks.audit_frame(trim(f)),audit_transition=transition))

core=wrap(parent)
process=courier.wrap(core,core.checks)
card_parent=panache.wrap(maps.wrap(process))
edition=instances.wrap(card_parent,card_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
