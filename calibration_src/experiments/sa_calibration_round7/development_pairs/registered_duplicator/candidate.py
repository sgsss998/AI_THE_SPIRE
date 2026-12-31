from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_family_candidate import edition as base
from . import session

FILES=('development_pairs/registered_duplicator/session.py','development_pairs/registered_duplicator/candidate.py',
       'development_pairs/event_deck_selection/session.py','grids/session.py','shop_range/followup/effects.py')
wrap=bind(builder.wrap,session=session,TAG='+duplicator-bound-single-card-v1',FILES=FILES)
runtime=wrap(base)
runtime.parent_edition=base
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
