from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_looter_bowl import core_entry as parent
from . import session
TAG='+guardian-crown-bowl-and-ordinary-explosive-potion-v1'
FILES=('development_pairs/registered_bowl_following/session.py','development_pairs/registered_bowl_following/core_entry.py',
       'development_pairs/fixed_bowl/session.py','boss_victory/session.py','special_loot/session.py')
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
