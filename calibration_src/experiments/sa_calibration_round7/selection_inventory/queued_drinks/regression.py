import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from . import candidate as extended,session
from .. import verify_belt as old
from ...campaign import write
from ...triage import rows
from ...wall.verify import legal,step
HERE=Path(__file__).resolve().parent


def compare(job):
    r,loc=job;e=extended.make_engine();s=extended.make_session(e);f=s.reset(r['seed']);out=[]
    for i,a in enumerate(r['actions']):
        if i in loc:
            prior=loc[i];have=set(legal(f));drops,uses,complete=session.menu(f,e._raw)
            assert (drops|uses)<=have
            assert f.policy_mask is not None or session.belt.GAP in f.action_gaps
            out.append(dict(index=i,belt=prior['belt'],complete=f.policy_mask is not None,
                gained=sorted(uses-set(prior['verified_drinks'])),prior_mask_complete=prior['new_full']))
        f=step(s,f,a)
    return dict(seed=r['seed'],steps=len(r['actions']),new_cases=out)

def main():
    materials=json.loads((HERE.parent/'BELT.json').read_text());g={}
    for row in materials['rows']:
        lo={r['index']:r for r in row['cases'] if not r['new_full'] and set(r['belt'])&session.POTIONS}
        if lo:g[row['seed']]=lo
    with ProcessPoolExecutor(3) as pool:result=list(pool.map(compare,[(r,g[r['seed']]) for _,r in rows(old.survey.RUNS/'discovery-300-v34') if r['seed'] in g]))
    checked=[s for r in result for s in r['new_cases']]
    formerly=materials['complete_after'];added=sum(r['complete'] for r in checked)
    assert len(checked)==114
    write(HERE/'REGRESSION.json',dict(branches='RESULT.json',games=len(result),decisions=len(checked),newly_complete=added,
         complete_in_466=formerly+added,still_partial_in_466=466-formerly-added,states=result))
    print(len(checked),added,466-formerly-added)
if __name__=='__main__':main()
