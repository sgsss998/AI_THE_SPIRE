"""Keep the six reversible Cauldron fields after the updated rewards and late combat."""
from . import process_death_and_bowl_rewards as map_return_parent
from .ordinary_pairs.reward_inventory.map_return.integration.compose import wrap
edition=wrap(map_return_parent,map_return_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
