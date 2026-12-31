"""Replay every affected original development hand even if the original mask claimed completeness."""
import json
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..queued_drinks import regression as parent
from . import session,candidate
from ...campaign import write
from ...triage import rows

_run_one=_local_dependencies(parent.compare,extended=candidate,session=session)


def compare(job):
    return _run_one(job)

def run():
    here=session.HERE;materials=json.loads((here.parent/'BELT.json').read_text())
    previous=json.loads((here.parent/'queued_drinks/REGRESSION.json').read_text());by_seed={}
    full={(r['seed'],q['index']) for r in previous['states'] for q in r['new_cases'] if q['complete']}
    for r in materials['rows']:
        untouched={t['index']:t for t in r['cases'] if not t['new_full'] and (r['seed'],t['index']) not in full and set(t['belt'])&session.POTIONS}
        if untouched:by_seed[r['seed']]=untouched
    jobs=[(r,by_seed[r['seed']]) for _,r in rows(parent.old.survey.RUNS/'discovery-300-v34') if r['seed'] in by_seed]
    with ProcessPoolExecutor(3) as pool: result=list(pool.map(compare,jobs))
    items=[q for r in result for q in r['new_cases']]
    restored=sum(x['complete'] for x in items)
    count=previous['complete_in_466']+restored
    write(here/'REGRESSION.json',dict(games=len(result),original_inputs=sum(r['steps'] for r in result),affected=len(items),
        newly_complete=restored,complete_in_466=count,remaining_in_466=466-count,states=result))
    print(len(result),len(items),restored,count,466-count)
if __name__=='__main__':run()
