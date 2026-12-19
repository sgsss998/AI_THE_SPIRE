"""Preserve the independent random process and both potion queues around the original room decisions."""
from . import verified_room_decisions as parent
from .late_shops.courier.training import candidate as courier
from .ordinary_pairs.brew import candidate as brew
from .ordinary_pairs.snecko import candidate as oil

brewing = brew.wrap(parent)
potions = oil.wrap(brewing)
edition = courier.wrap(potions, potions.checks)
make_engine = edition.make_engine
make_session = edition.make_session
interface_signature = edition.interface_signature
courier_parent_signature = edition.courier_parent_signature
courier_extra = edition.courier_extra
checks = edition.checks
