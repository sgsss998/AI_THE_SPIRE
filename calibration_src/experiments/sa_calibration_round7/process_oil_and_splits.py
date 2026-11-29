"""Sign the original potion-cost, physical card and split corrections without changing the model shape."""
from . import verified_boss_and_rewards as parent
from .development_pairs.following_combat import candidate as following
from .late_shops.courier.training import candidate as courier
from .ordinary_pairs.brew import candidate as brew
from .ordinary_pairs.snecko import candidate as oil

physical = following.wrap(parent)
brewing = brew.wrap(physical)
potions = oil.wrap(brewing)
edition = courier.wrap(potions, potions.checks)
make_engine = edition.make_engine
make_session = edition.make_session
interface_signature = edition.interface_signature
courier_parent_signature = edition.courier_parent_signature
courier_extra = edition.courier_extra
checks = edition.checks
