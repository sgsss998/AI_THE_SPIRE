"""Candidate with the revised elite reward bound below the process-randomness coordinates."""
from ... import process_room_and_chest as base
from ...late_shops.courier.training import candidate as process
from . import elite_bowl
parent=elite_bowl.wrap(base.potions)
edition=process.wrap(parent,parent.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
