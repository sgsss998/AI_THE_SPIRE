"""Use original room decisions and verified belt choices with independently registered shop randomness."""
from . import verified_linked_chest_and_speed as parent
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
