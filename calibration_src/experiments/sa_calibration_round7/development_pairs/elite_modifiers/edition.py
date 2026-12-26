from ... import verified_city_and_matches as previous
from ...late_shops.courier.training import candidate as process
from .candidate import wrap
parent=wrap(previous)
edition=process.wrap(parent,parent.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
