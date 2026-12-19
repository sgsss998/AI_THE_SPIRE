"""Keep outstanding Cauldron inventory on the map alongside the updated elite and city decisions."""
from . import process_elite_and_city as map_return_parent
from .ordinary_pairs.reward_inventory.map_return.integration.compose import wrap
edition=wrap(map_return_parent,map_return_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
