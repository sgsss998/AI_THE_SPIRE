"""Train with the same signed session and action coordinates as the registered replay."""
from ..registered_dagger_roster.integration import gym_for
from ..registered_sentry_boundary.predator.gym_env import SilentA20 as SentryGym
from . import edition

RewardGym = gym_for(edition.reward, SentryGym)
SilentA20 = gym_for(edition.runtime, RewardGym)
