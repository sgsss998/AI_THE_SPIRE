"""Registered 3446/224 edition for campfires, event card choices and Nightmare after boss revival."""
from . import returned_campfire_event_choices as panache_parent
from .deep_state.historical_routes.current.build_paths.panache.wide.compose import wrap
edition=wrap(panache_parent,panache_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
