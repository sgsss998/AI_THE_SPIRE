"""Hash every strategy source, including the frozen simulator-side planner used for action choice."""
from hashlib import sha256
from pathlib import Path
import json
from .tournament import HERE
ROOT=HERE.parents[3]
PROGRAM=(
    'experiments/sa_calibration_round7/deep_state/endgame_search/late_policy.py',
    'experiments/sa_calibration_round7/deep_state/endgame_search/keys.py',
    'experiments/sa_calibration_round7/deep_state/endgame_search/compact.py',
    'experiments/sa_calibration_round7/deep_state/endgame_search/tournament.py',
    'experiments/sa_calibration_round7/deep_state/endgame_search/battle.cpp',
    'experiments/sa_calibration_round7/deep_state/natural/opening_portfolio.py',
    'experiments/sa_calibration_round7/deep_state/natural/city_survival.py',
    'experiments/sa_calibration_round7/deep_state/natural/public_deep.py',
    'experiments/sa_calibration_round7/deep_state/natural/run.py',
    'experiments/sa_calibration_round7/deep_state/natural/search.cpp',
    'experiments/sa_calibration_round7/deep_state/natural/beam.hpp',
    'experiments/sa_calibration_round7/deep_state/natural/loop_guard.py',
    'experiments/sa_calibration_round7/deep_state/natural/noncombat.py',
    'experiments/sa_calibration_round7/deep_state/natural/supply_policy.py',
    'experiments/sa_calibration_round7/deep_state/gremlin_leader/verify.py',
    'experiments/sa_calibration_round7/deep_state/gremlin_leader/session.py',
    'experiments/sa_calibration_round7/death_family/thief_rewards/observation/build.py',
    'experiments/sa_calibration_round7/episode.py',
    'experiments/sa_calibration_round7/grids/verify.py',
    'experiments/sa_calibration_round6/reference.py',
    'src/silent_env/observation.py',
)
def describe():
    files={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in PROGRAM}
    return dict(sha256=sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                source_sha256=files,schema='r7-late-policy-v1',
                entry='experiments.sa_calibration_round7.deep_state.endgame_search.late_policy.game',
                assignment='Determine the seed, game version and collect_keys setting before running. No route or seed lookup.',
                settings=dict(opening_width=90,city_width=240,boss_width=220,boss_plans=12,post_boss_width=90))
if __name__=='__main__':
    q=describe();(HERE/'POLICY_MANIFEST.json').write_text(json.dumps(q,indent=2)+'\n');print(q['sha256'],len(q['source_sha256']))
