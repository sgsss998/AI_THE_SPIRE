"""Install the actor binding at the core while keeping all v82 reward, potion, RNG and map coordinates."""
from .... import verified_original_gifts as base
from . import restore
from ....late_shops.courier.training import candidate as process
from ....ordinary_pairs.reward_inventory.map_return.integration import compose
core=restore.wrap(base)
map_return_parent=process.wrap(core,core.checks)
edition=compose.wrap(map_return_parent,map_return_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
