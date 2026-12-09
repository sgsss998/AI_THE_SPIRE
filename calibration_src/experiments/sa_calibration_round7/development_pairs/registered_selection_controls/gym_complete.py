from ..registered_dagger_roster.integration import gym_for
from .gym_env import SilentA20 as ParentGym
from . import complete
SilentA20=gym_for(complete,ParentGym)
