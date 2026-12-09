"""Run the signed edition on all retained event, city, and elite examples, from the first choice."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign, returned_shop_and_card_identity as edition
from ..v77 import retained as previous
from ..v77.failures import HERE as FAILURES

HERE = Path(__file__).resolve().parent

def one(case):
    return bind(previous.one, edition=edition, HERE=HERE)(case)

def run():
    reference = campaign.read(previous.HERE / 'RETAINED.json')
    jobs = [(row['label'], row['job']) for row in reference['cases']]
    for idx in (315, 3260, 2572, 2457, 2272):
        jobs.append((str(idx), campaign.read(FAILURES / f'{idx}.json')['job']))
    assert len(jobs) == len({j['seed'] for _, j in jobs}) == 18
    with ProcessPoolExecutor(2) as pool:
        results = list(pool.map(one, jobs))
    campaign.write(HERE / 'RETAINED.json', dict(edition=edition.__name__, cases=results,
                   source_sha256=campaign.sha(previous.HERE / 'RETAINED.json')))

if __name__ == '__main__':
    run()
