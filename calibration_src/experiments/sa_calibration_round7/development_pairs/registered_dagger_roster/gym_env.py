from ..registered_unified_candidate.gym_env import SilentA20 as ParentGym
from . import edition
from .integration import gym_for
SilentA20=gym_for(edition,ParentGym)
