from ..registered_joint_boundaries.gym_env import SilentA20 as ParentGym
from ..registered_dagger_roster.integration import gym_for
from . import edition

SlimeGym = gym_for(edition.slime,ParentGym)
RewardGym = gym_for(edition.reward,SlimeGym)
SilentA20 = gym_for(edition.runtime,RewardGym)
