"""Append the decision-relevant cards-remaining value to the fully combined candidate."""
from . import returned_relics_and_panache_targets as panache_parent
from .deep_state.historical_routes.current.build_paths.panache.wide.compose import wrap
edition=wrap(panache_parent,panache_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
