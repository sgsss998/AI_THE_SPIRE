"""Recheck ordinary discard and actual reward findings on a single signed runtime."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign,returned_shop_and_bowl_rewards as edition
from ..v77 import retained as baseline
from ..v78.retained import HERE as OLD
HERE=Path(__file__).resolve().parent
def one(args):
    return bind(baseline.one,edition=edition,HERE=HERE)(args)
def run():
    source=campaign.read(OLD/'RETAINED.json')
    jobs=[(r['label'],r['job']) for r in source['cases']]
    survey=OLD.parent/'death_survey'
    rows=campaign.read(survey/'ROUTES.json')
    for case in rows['cases']:
        idx=case['index'];row=campaign.read(survey/'cases'/f'{idx}.json')
        jobs.append(('discard-'+str(idx),row['job']))
    assert len(jobs)==len({r['seed'] for _,r in jobs})
    jobs.sort(key=lambda item:0 if item[0] in ('315','3260') else 1)
    with ProcessPoolExecutor(2) as pool:results=list(pool.map(one,jobs))
    campaign.write(HERE/'RETAINED.json',dict(edition=edition.__name__,cases=results,older_cases=campaign.sha(OLD/'RETAINED.json'),
                   discard_cases=campaign.sha(survey/'ROUTES.json')))
if __name__=='__main__':run()
