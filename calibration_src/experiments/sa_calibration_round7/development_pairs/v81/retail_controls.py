"""Replay the older counterexample and actual seven-frame original on the combined interface."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign,panache_relics_and_encounters as edition
from ...deep_state.historical_routes.current.build_paths.panache.wide import verify,original_pair
from ..reward_cohort import verify as prizes
HERE=Path(__file__).resolve().parent

def save(path,row):
    campaign.write(HERE/path.name,row)
def run(kind):
    if kind=='collision':
        bind(verify.run,edition=edition,write=save)()
    elif kind=='original':
        bind(original_pair.run,edition=edition,write=save)()
    elif kind=='rewards':
        run_one=bind(prizes.one,edition=edition)
        rows=[run_one(path) for path in sorted(prizes.HERE.glob('RETAIL_*_*.json'))]
        campaign.write(HERE/'REWARD_CONTROLS.json',dict(signature=edition.interface_signature().state_sha256,cases=rows))
        print(len(rows),'original reward branches reproduced.',flush=True)
    else:raise ValueError(kind)
if __name__=='__main__':
    import sys
    for mode in sys.argv[1:]:run(mode)
