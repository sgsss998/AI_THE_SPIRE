from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from ..wall.verify import step,legal
from ..event_results import session as events
from experiments.sa_calibration_round6.reference import read,write,sha
from . import candidate,survey


def run(row):
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(row['seed'])
    for i,a in enumerate(row['actions']):
        if a not in legal(f):return dict(seed=row['seed'],reached=False,prefix=i+1,page=f.page)
        f=step(s,f,a)
    old=f.page
    record=dict(seed=row['seed'],reached=old=='COMBAT_REWARD',page=old)
    if old!='COMBAT_REWARD':return record
    v=f.state.vector
    initial=[[int(y) for y in v[i:i+6]] for i in range(322,382,6) if v[i]]
    record.update(initial=initial,initial_belt=list(v[16:22]),initial_actions=legal(f),rewards=[],unsupported=[],actions=[])
    back=False
    for _ in range(15):
        v=f.state.vector
        choices=legal(f)
        physical=[i for i in choices if 110<=i<170]
        receipt=None
        all_rows=[(110+n,v[322+6*n:328+6*n]) for n in range(10) if v[322+6*n] and not v[326+6*n]]
        held=dict(events.relics(v))
        blocked=all(v[17:17+int(v[16])]) and events.relic_id('SOZU') not in held
        no_space={aid for aid,row in all_rows if row[0]==3 and blocked}
        discards=[i for i in choices if 105<=i<110]
        if no_space and discards:
            # The full-belt click must keep the identical item and inventory. Then free a real slot.
            pose=next((x for x in no_space if x in choices),None)
            if pose is not None and not record.get('full_click'):
                later=step(s,f,pose)
                assert later.state.vector==f.state.vector and later.engine_steps==f.engine_steps
                record['full_click']=pose
                f=later
            a=discards[0]
        elif f.page=='CARD_REWARD' and not back and 177 in choices:
            a=177;back=True
        elif physical:
            a=physical[-1] if row['seed']%2 else physical[0]
            index=322+6*(a-110)
            k,n=int(v[index]),int(v[index+1])
            if k in (1,3,4):receipt=[k,n,int(v[index+2])]
        else:
            a=171;record['unsupported']=[list(x) for _,x in all_rows]
        f=step(s,f,a)
        record['actions'].append(a)
        if receipt:record['rewards'].append(receipt)
        if a==171:
            assert f.state.vector[6]==5
            record['ended']=True
            return record
    raise AssertionError(('Incomplete transactions',row['seed']))


def main():
    rows=survey.fixed()
    old={r['seed']:r for r in read(survey.HERE/'V8_FRONTIERS.json')}
    jobs=[r for r in rows if old.get(r['seed'],{}).get('before',[0]*7)[3:6]==[9,1,5]]
    with ProcessPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(run,jobs,chunksize=4))
    success=[r for r in results if r['reached']]
    write(survey.HERE/'RESULT.json',dict(source=survey.V8,original_stops=len(results),opened=len(success),
                                         full_receipts=sum(not r['unsupported'] for r in success),runtime=sha(survey.HERE/'session.py'),cases=results))
    print(len(results),len(success),sum(not r['unsupported'] for r in success))


if __name__=='__main__':main()
