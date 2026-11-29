"""Register each shop random stream on the verified physical card-choice edition."""
from . import verified_campfire_event_choices as parent
from .late_shops.courier.training import candidate as process
edition=process.wrap(parent,parent.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
