"""Expose the unchanged pending potion and return-to-map coordinates on this edition."""
from . import process_campfire_event_choices as map_return_parent
from .ordinary_pairs.reward_inventory.map_return.integration.compose import wrap
edition=wrap(map_return_parent,map_return_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
