from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round6.reference import read, write
from .. import survey
from ..gifts import verify as bottles, verify_orrery as bundles
from . import current

def run():
    cases = {(r['seed'], r['step']) for r in read(survey.HERE/'gifts/ORRERIES.json') if not r['offered']}
    boxes = bind(bundles.exercise, candidate=current)
    result = [boxes(job) for job in bundles.jobs() if (job[0]['seed'], job[1]['step']) in cases]
    former = read(survey.HERE/'payment/LATEST_MIXED.json')['replays']
    for row in former[1::2]:
        for shop in row['shops']:
            for d in shop['missing']:
                if d['item'] != 'CAULDRON':
                    continue
                record = next(x for x in survey.all_gap_rows(row['cohort']) if x['seed'] == row['seed'])
                r = bind(bottles.exercise, candidate=current)((record,shop,d))
                result.append(dict(r, held=shop['held']))
    assert len(result) == 5 and all(r['offered'] for r in result)
    write(survey.HERE/'typed_gifts/BRANCHES.json',result)

if __name__ == '__main__': run()
