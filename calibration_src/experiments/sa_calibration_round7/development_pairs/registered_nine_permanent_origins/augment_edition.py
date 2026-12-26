"""Public edition for the both Drug Dealer transforms with Bottled Lightning."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_dagger_roster import integration
from . import augment,source
TAG='+bottled-drug-dealer-occurrences-v1'
FILES=('development_pairs/registered_nine_permanent_origins/augment.py','development_pairs/registered_nine_permanent_origins/augment_edition.py','development_pairs/registered_permanent_transforms/session.py','development_pairs/registered_permanent_transforms/rules.py','development_pairs/registered_permanent_transforms/transform.cpp','development_pairs/registered_permanent_grids/kernel.py','deep_events/augmenter/POOLS.json','development_pairs/event_deck_selection/session.py','development_pairs/registered_bandit_mask_loot/core_entry.py','development_pairs/registered_dagger_roster/integration.py')
_wrapped=bind(builder.wrap,TAG=TAG,FILES=FILES,session=augment)
def wrap(parent):
    candidate=_wrapped(parent);candidate.parent_edition=parent;return candidate
runtime=wrap(source.parent);parent_edition=source.parent
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
geometry=integration.geometry_for(runtime,source.parent.geometry)
SilentA20=integration.gym_for(runtime,source.parent.SilentA20)
