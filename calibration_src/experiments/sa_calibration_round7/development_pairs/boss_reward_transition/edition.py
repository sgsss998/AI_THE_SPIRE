"""Install the physical-income validator before the two registered outer observation layers."""
from ... import returned_relics_and_panache_targets as baseline,panache_relics_and_encounters as wide_parent
from ...late_shops.courier.training import candidate as process
from ...ordinary_pairs.reward_inventory.map_return.integration.compose import wrap as returned
from ...deep_state.historical_routes.current.build_paths.panache.wide.compose import wrap as wide
from .candidate import wrap

core=wrap(baseline.map_return_parent.parent)
map_return_parent=process.wrap(core,core.checks)
edition=returned(map_return_parent,map_return_parent.interface_signature())
make_engine,make_session=edition.make_engine,edition.make_session
interface_signature,checks=edition.interface_signature,edition.checks

def with_parent(parent):
    if parent is baseline:return edition
    if parent is wide_parent:return wide(edition,edition.interface_signature())
    raise ValueError('Use candidate.wrap for a different ordinary parent')
