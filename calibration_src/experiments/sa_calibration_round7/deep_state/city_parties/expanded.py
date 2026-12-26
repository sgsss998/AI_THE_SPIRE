"""Use the same physical checks for a three-Byrd encounter and for a living Centurion after the Mystic dies."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import session as base

THREE_BIRDS=('BYRD','BYRD','BYRD')
HEALERS=('CENTURION','MYSTIC')
def key(names):return tuple(base.family.MONSTERS[n]+1 for n in names)
rules={**base.RULES,key(THREE_BIRDS):base.inspector(THREE_BIRDS,{'BYRD'},{'FLIGHT'}),
       key(HEALERS):base.inspector(HEALERS,{'MYSTIC'})}
attach=_local_dependencies(base.attach,RULES=rules)
