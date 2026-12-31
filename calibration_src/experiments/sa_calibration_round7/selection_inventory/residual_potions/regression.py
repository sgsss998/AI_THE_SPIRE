import json
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..queued_drinks import regression as first
from . import session,candidate
from ...triage import rows
from ...campaign import write
_run=_local_dependencies(first.compare,extended=candidate,session=session)
def one(job):return _run(job)
def main():
    here=session.HERE;materials=json.loads((here.parent/'BELT.json').read_text())
    prev=json.loads((here.parent/'remaining_belt/REGRESSION.json').read_text());groups={}
    for game in materials['rows']:
        found={case['index']:case for case in game['cases'] if set(case['belt'])&session.POTIONS}
        if found:groups[game['seed']]=found
    jobs=[(r,groups[r['seed']]) for _,r in rows(first.old.survey.RUNS/'discovery-300-v34') if r['seed'] in groups]
    with ProcessPoolExecutor(3) as pool:records=list(pool.map(one,jobs))
    allcases=[x for g in records for x in g['new_cases']];gained=sum(c['complete'] for c in allcases)
    total=prev['complete_in_466']+gained
    write(here/'REGRESSION.json',dict(games=len(records),inputs=sum(g['steps'] for g in records),affected=len(allcases),newly_complete=gained,complete_in_466=total,remaining_in_466=466-total,games_checked=records))
    print(len(allcases),gained,total,466-total)
if __name__=='__main__':main()
