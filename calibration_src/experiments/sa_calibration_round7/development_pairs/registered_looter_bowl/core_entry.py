from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as generator
from ..registered_stage_calibration import core_entry as parent
from . import session

TAG='+stolen-gold-with-bowl-and-crown-v1'
FILES=tuple('development_pairs/registered_looter_bowl/'+n for n in ('core_entry.py','session.py'))+(
      'linked_loot/purse.py','special_loot/session.py','reward_family/returned_gold.py','advanced_choices/rewards.py')
wrap=bind(generator.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
