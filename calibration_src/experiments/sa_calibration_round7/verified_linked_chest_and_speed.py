"""Restore the physical belt choices while a linked chest or a Secret Weapon grid is open."""
from . import verified_room_decisions as rooms
from .development_pairs.following_combat import speed_grid
from .ordinary_pairs.reward_inventory.chest import adapter as chest

speed = speed_grid.wrap(rooms)
edition = chest.wrap(speed)
make_engine = edition.make_engine
make_session = edition.make_session
interface_signature = edition.interface_signature
checks = edition.checks
