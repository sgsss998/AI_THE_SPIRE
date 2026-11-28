"""Pair each shop from an archived cohort on the same original action prefix."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from . import survey
from ..shop_range import audit
from ..wall.verify import step,legal
from experiments.sa_calibration_round6.reference import write,read

def inspect(job):
    row,label,edition=job
    m=import_module(edition);e=m.make_engine();s=m.make_session(e);f=s.reset(row['seed']);probes=[];action_count=0
    for action_count,aid in enumerate(row['actions']):
        if f.page=='SHOP_SCREEN':
            v=e._inner._parent.state.vector;offers=set(legal(f));missing=[]
            for offset,(slot,r) in enumerate(audit.shop_rows(v)):
                if r[5] and 110+offset not in offers:
                    typ=int(r[0]);name=audit.REL.get(r[1]) if typ==2 else audit.POT.get(r[1]) if typ==3 else int(r[1])
                    missing.append(dict(action=110+offset,slot=slot,kind=typ,item=name,price=int(r[3])))
            probes.append(dict(step=action_count,floor=int(v[3]),gold=int(v[2]),gap=f.action_gaps,complete=f.policy_mask is not None,
                missing=missing,held=[audit.REL[k] for k in v[32:32+2*int(v[23]):2]],slots=list(v[17:17+int(v[16])])))
        if aid not in legal(f):break
        f=step(s,f,aid)
    else:action_count=len(row['actions'])
    return dict(seed=row['seed'],cohort=label,edition=edition,archived_actions=len(row['actions']),replayed_actions=action_count,shops=probes)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('label');cli.add_argument('edition');cli.add_argument('out');cli.add_argument('--workers',type=int,default=2);cli.add_argument('--same-cohort');a=cli.parse_args()
    jobs=[(r,a.label,a.edition) for r in survey.all_gap_rows(a.label)]
    if a.same_cohort:
        seeds={r['seed'] for r in read(survey.HERE/(a.same_cohort+'.json'))};jobs=[j for j in jobs if j[0]['seed'] in seeds]
        assert len(jobs)==len(seeds)
    with ProcessPoolExecutor(a.workers) as pool:
        results=[]
        for x in pool.map(inspect,jobs):results.append(x)
    write(survey.HERE/(a.out+'.json'),results)
    print(len(results),sum(len(x['shops']) for x in results),Counter(x['complete'] for r in results for x in r['shops']))
