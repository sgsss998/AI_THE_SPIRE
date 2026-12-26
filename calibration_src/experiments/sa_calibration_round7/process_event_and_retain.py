"""Replay physical event outcomes and retained-card splits with the independent process state."""
from . import verified_event_and_retain as parent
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
