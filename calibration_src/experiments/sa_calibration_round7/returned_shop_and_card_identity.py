"""Retain the outstanding Cauldron offers while testing the shared card and combat corrections."""
from . import process_card_identity_and_modifiers as map_return_parent
from .ordinary_pairs.reward_inventory.map_return.integration.compose import wrap

edition = wrap(map_return_parent, map_return_parent.interface_signature())
make_engine = edition.make_engine
make_session = edition.make_session
interface_signature = edition.interface_signature
checks = edition.checks
