from ... import verified_modifiers_and_card_identity as original_core
from ...late_shops.courier.training import candidate as process
from ...ordinary_pairs.reward_inventory.map_return.integration import compose
from . import candidate
core=candidate.wrap(original_core)
map_return_parent=process.wrap(core,core.checks)
edition=compose.wrap(map_return_parent,map_return_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
