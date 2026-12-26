"""Replay the original victory and require the complete prior Gym observation/action stream."""
import json
from pathlib import Path
from ..registered_gym_reward_coverage.gym_check import check
from . import edition, gym_env

HERE = Path(__file__).resolve().parent

def run():
    check(edition, gym_env, HERE)
    baseline = json.loads((HERE.parent / 'registered_heart_gym' / 'GYM_REPLAY.json').read_bytes())
    result = json.loads((HERE / 'GYM_REPLAY.json').read_bytes())
    for key in ('seed', 'completed', 'planned', 'first_difference', 'legacy_stream', 'current_stream',
                'menu_changes', 'verified_menus', 'late_floors', 'terminal', 'total_reward'):
        if result[key] != baseline[key]:
            raise AssertionError(f'Heart replay differs from registered Gym evidence: {key}')

if __name__ == '__main__':
    run()
