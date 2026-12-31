"""Ship both verified inventory controls on the public training path."""
from ..registered_gym_reward_coverage import core_entry as brew
from ..registered_heart_grid_belt import core_entry as camp

core=camp.wrap(brew)
TAG=camp.TAG
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
