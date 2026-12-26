"""Development candidate with independently verified Wheel, chest, event-board and combat actions."""
from ..death_causes.edition import core as combat
from ..matching_inventory import candidate as matching
from . import candidate
from ...late_shops.courier.training import candidate as process
from ...ordinary_pairs.reward_inventory.map_return.integration.compose import wrap
core=candidate.wrap(matching.wrap(combat))
map_return_parent=process.wrap(core,core.checks)
edition=wrap(map_return_parent,map_return_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
