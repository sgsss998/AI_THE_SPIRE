"""Replay all registered permanent selection gaps with the displayed originals, cause, belt and game input."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..reward_cohort import capture as earlier
from ... import campaign
HERE=Path(__file__).resolve().parent
def one(i):
    return bind(earlier.one,HERE=HERE)(i)
def run():
    cases=campaign.read(earlier.SOURCE/'RESULT.json')['remaining']
    indices=[]
    for i in cases:
        r=campaign.read(earlier.SOURCE/f'{i}.json')['after']['first_partial']
        if r and r['after']['page'] in ('PERMANENT_CARD_GRID','PERMANENT_UPGRADE_GRID','GRID_UNVERIFIED','BOSS_EMPTY_CAGE_GRID'):
            indices.append(i)
    (HERE/'cases').mkdir(exist_ok=True)
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(one,indices))
    counts=Counter((r['page'],r['original_problem']['before']['event'],r['previous_scene'],tuple(r['after']['belt'])) for r in rows)
    campaign.write(HERE/'GROUPS.json',dict(source=campaign.sha(earlier.SOURCE/'RESULT.json'),indices=indices,
                   groups=[dict(page=k[0],event=k[1],previous=k[2],belt=k[3],count=n) for k,n in counts.most_common()]))
    print(len(rows),len(counts),'separate contexts',flush=True)
if __name__=='__main__':run()
