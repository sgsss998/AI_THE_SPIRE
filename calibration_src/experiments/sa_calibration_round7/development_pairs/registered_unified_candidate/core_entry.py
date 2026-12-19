"""Keep the verified Heart menus and install the verified three-shapes rule once."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_heart_gym import core_entry as heart
from ..registered_three_shapes import core_entry as shapes

TAG = shapes.TAG
_files = ('core_entry', 'process_entry', 'map_entry', 'panache_entry', 'edition',
          'geometry', 'gym_env')
_paths = tuple(f'development_pairs/registered_unified_candidate/{name}.py' for name in _files)
core = bind(shapes.wrap, FILES=shapes.FILES + _paths)(heart)
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
