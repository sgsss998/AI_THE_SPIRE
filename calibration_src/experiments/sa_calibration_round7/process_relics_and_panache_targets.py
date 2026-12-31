"""Register shop randomness for the full reward and surviving-target candidate."""
from . import verified_relics_and_panache_targets as parent
from .late_shops.courier.training import candidate as process
edition=process.wrap(parent,parent.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
