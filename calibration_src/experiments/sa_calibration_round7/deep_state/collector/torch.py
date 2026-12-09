"""Allow actions on verified surviving actors after an original Torch Head dies."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..city_parties import companions
base=companions.expanded.base
NAMES=('TORCH_HEAD','TORCH_HEAD','THE_COLLECTOR')
rules={**companions.rules,companions.expanded.key(NAMES):base.inspector(NAMES,{'TORCH_HEAD'},{'MINION'})}
attach=_local_dependencies(base.attach,RULES=rules)
