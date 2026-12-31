"""Public edition for the three ordered Astrolabe transformations."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_dagger_roster import integration
from . import astro,source
TAG='+ordered-astrolabe-colorless-bottle-v1'
FILES=('development_pairs/registered_nine_permanent_origins/astro.py','development_pairs/registered_nine_permanent_origins/astro_edition.py','boss_victory/astrolabe.py','deep_events/augmenter/POOLS.json','deep_events/augmenter/session.py','shop_range/audit.py','shop_range/followup/effects.py','development_pairs/discovery_boundaries/smith.py','development_pairs/registered_permanent_grids/kernel.py','development_pairs/registered_permanent_grids/astro_kernel.cpp','development_pairs/event_deck_selection/session.py','development_pairs/registered_bandit_mask_loot/core_entry.py','development_pairs/registered_dagger_roster/integration.py')
_wrapped=bind(builder.wrap,TAG=TAG,FILES=FILES,session=astro)
def wrap(parent):
    candidate=_wrapped(parent);candidate.parent_edition=parent;return candidate
runtime=wrap(source.parent);parent_edition=source.parent
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
geometry=integration.geometry_for(runtime,source.parent.geometry)
SilentA20=integration.gym_for(runtime,source.parent.SilentA20)
