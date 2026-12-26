"""Handle the surviving Mystic after its Centurion dies, and the Chosen after its Cultist dies."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import expanded

HEALERS=expanded.HEALERS
CULTISTS=('CULTIST','CHOSEN')
GUARDIANS=('SENTRY','SPHERIC_GUARDIAN')
rules={**expanded.rules,expanded.key(HEALERS):expanded.base.inspector(HEALERS,HEALERS),
       expanded.key(CULTISTS):expanded.base.inspector(CULTISTS,{'CULTIST'}),
       expanded.key(GUARDIANS):expanded.base.inspector(GUARDIANS,{'SENTRY'})}
attach=_local_dependencies(expanded.base.attach,RULES=rules)
