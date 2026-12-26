"""Drive the complete original victory through the exact API used to train a policy."""
from pathlib import Path
from ..registered_gym_reward_coverage.gym_check import check
from . import edition,gym_env
HERE=Path(__file__).resolve().parent
if __name__=='__main__':check(edition,gym_env,HERE)
