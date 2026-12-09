"""Run the campfire changes on the same signed shop, map and model adapters as the full environment."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import verified_original_gifts as before
from ..reward_cohort import candidate
from . import session
from ...late_shops.courier.training import candidate as process
from ...ordinary_pairs.reward_inventory.map_return.integration.compose import wrap as map_view
from ...deep_state.historical_routes.current.build_paths.panache.wide.compose import wrap as wide_view

core=bind(candidate.wrap,session=session,TAG='+physical-campfire-belt-and-cancel-v1',
          SOURCES=('development_pairs/campfire_inventory/session.py','development_pairs/campfire_inventory/edition.py'))(before)
shop=process.wrap(core,core.checks)
mapped=map_view(shop,shop.interface_signature())
panache_parent=SimpleNamespace(**dict(vars(mapped),map_return_parent=shop))
edition=wide_view(panache_parent,panache_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
