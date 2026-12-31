from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
from . import kernel,session
from . import runtime
from ..card_potions.verify import old
from ...campaign import write
from ...triage import rows
from ...wall.verify import legal,step

def job(arg):
    row,oldcases=arg;e=runtime.make_engine();s=runtime.make_session(e);f=s.reset(row['seed']);out=[]
    for i,aid in enumerate(row['actions']):
        if i in oldcases:
            c=oldcases[i];available=legal(f)
            assert f.policy_mask==f.supported_actions and not f.action_gaps,(row['seed'],i,f.action_gaps)
            assert all(x in available for x in c['usable']+c['discard'])
            if not c['complete']:
                slot=c['belt'].index('SMOKE_BOMB');assert 70+slot in available
            assert not runtime.checks.audit_frame(f)
            out.append(dict(index=i,previously_full=c['complete'],smoke='SMOKE_BOMB' in c['belt'],available=available))
        f=step(s,f,aid)
    return dict(seed=row['seed'],steps=len(row['actions']),page=f.page,cases=out)
def main():
    known=json.loads((kernel.HERE.parent/'residual_potions/ALL_466.json').read_text());r={g['seed']:{c['index']:c for c in g['cases']} for g in known['records']}
    jobs=[(raw,r[raw['seed']]) for _,raw in rows(old.survey.RUNS/'discovery-300-v34') if raw['seed'] in r]
    with ProcessPoolExecutor(3) as pool:g=list(pool.map(job,jobs))
    rr=[c for x in g for c in x['cases']];assert len(rr)==466 and sum(not c['previously_full'] for c in rr)==8
    write(kernel.HERE/'ALL_466.json',dict(games=len(g),steps=sum(x['steps'] for x in g),complete=len(rr),additional=8,original_endings=dict(Counter(x['page'] for x in g)),records=g))
    print(len(g),sum(x['steps'] for x in g),len(rr))
if __name__=='__main__':main()
