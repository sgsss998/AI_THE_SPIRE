"""Allow the original three- or four-enemy shape formation to include its Spheric Guardian."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..shape_parties import session as shapes
from ..city_parties.session import inspector
types=shapes.NAMES+('SPHERIC_GUARDIAN',)
attach=_local_dependencies(shapes.attach,IDS={shapes.family.MONSTERS[n]+1 for n in types},
                           check=inspector(types,types,('BARRICADE','ARTIFACT')))
