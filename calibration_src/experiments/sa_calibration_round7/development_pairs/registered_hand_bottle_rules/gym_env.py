from ..registered_dagger_roster.integration import gym_for
from ..registered_unified_candidate.gym_env import SilentA20 as ParentGym
from . import edition
SilentA20=gym_for(edition,ParentGym)
