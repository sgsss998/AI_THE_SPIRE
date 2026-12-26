"""Public edition for the the Duplicator event with acquisition-neutral relics."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_dagger_roster import integration
from . import duplicate,source
TAG='+duplicator-exact-acquisition-neutral-v1'
FILES=('development_pairs/registered_nine_permanent_origins/duplicate.py','development_pairs/registered_nine_permanent_origins/duplicate_edition.py','development_pairs/registered_duplicator/session.py','shop_range/followup/effects.py','grids/session.py','development_pairs/event_deck_selection/session.py','development_pairs/registered_bandit_mask_loot/core_entry.py','development_pairs/registered_dagger_roster/integration.py')
_wrapped=bind(builder.wrap,TAG=TAG,FILES=FILES,session=duplicate)
def wrap(parent):
    candidate=_wrapped(parent);candidate.parent_edition=parent;return candidate
runtime=wrap(source.parent);parent_edition=source.parent
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
geometry=integration.geometry_for(runtime,source.parent.geometry)
SilentA20=integration.gym_for(runtime,source.parent.SilentA20)
