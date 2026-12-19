"""Register ordered permanent transforms after the published public parent."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_family_candidate import edition as base
from . import session

FILES=tuple('development_pairs/registered_permanent_transforms/'+name for name in ('candidate.py','session.py','rules.py','transform.cpp'))+(
    'development_pairs/event_deck_selection/session.py','development_pairs/registered_permanent_grids/kernel.py','deep_events/augmenter/POOLS.json')
wrap=bind(builder.wrap,session=session,TAG='+ordered-event-permanent-transforms-v1',FILES=FILES)
runtime=wrap(base)
runtime.parent_edition=base
make_session,make_engine=runtime.make_session,runtime.make_engine
interface_signature,checks=runtime.interface_signature,runtime.checks
