"""Keep the complete process state on the boss, party and shop-reward calibration candidate."""
from . import verified_boss_and_rewards as parent
from .late_shops.courier.training import candidate as courier
from .ordinary_pairs.brew import candidate as brew

inner = brew.wrap(parent)
edition = courier.wrap(inner, inner.checks)
make_engine = edition.make_engine
make_session = edition.make_session
interface_signature = edition.interface_signature
courier_parent_signature = edition.courier_parent_signature
courier_extra = edition.courier_extra
checks = edition.checks
