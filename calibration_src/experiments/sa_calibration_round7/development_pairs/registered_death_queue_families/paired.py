from concurrent.futures import ProcessPoolExecutor
import sys
from ..registered_death_lifecycle import paired as old,capture
from ..registered_death_lifecycle import survey as history
from . import candidate,survey
def test(spec):
    i=int(spec.split('/')[0]);mode=spec.split('/')[1] if '/' in spec else 'present'
    c=next(x for x in history.campaign.read(history.HERE/'SOURCE_52.json')['cases'] if x['index']==i)
    actions=capture.recover(c);e,s,f=old.replay(candidate,c['job'],actions[:-1]);lookup={};result=[]
    path=survey.HERE/f'ORIGINAL_{i}_{mode}.json';native=survey.d.read(path)
    for j,r in enumerate(native['rows']):
        if j:
            a=actions[-1] if j==1 else int(mode[7:]);p=f;f=old.step(s,f,a);assert not candidate.checks.audit_transition(p,a,f)
        assert not candidate.checks.audit_frame(f)
        w=r['witness']
        raw_powers=dict(w['powers'])
        # NoDrawPower has no stack size. The native -1 and the schema's presence bit represent the same rule.
        powers={k:(int(bool(n)) if k=='No Draw' else n) for k,n in raw_powers.items()}
        if j:
            snap=old.old.source.snapshot(e,f)
            for key,pile in zip(('hand','discard','draw','exhaust'),[*snap['piles'][:3],snap['exhaust']]):
                if len(w[key])!=len(pile):continue
                for real,model in zip(w[key],pile):
                    uid,face,up,cost,free=real
                    if (uid not in lookup and model[1] not in lookup.values() and face==snap['names'][model[0]-1]=='Shiv'
                          and (up,cost,free)==(model[2],model[4],bool(model[5]))):
                        lookup[uid]=model[1]
        dif,rights=old.compare(e,f,dict(r,witness=dict(w,powers=powers)),lookup,j==0)
        result.append(dict(n=f.engine_steps,differences=dif,menu=rights,gaps=f.action_gaps))
    sig=candidate.interface_signature().state_sha256;p=survey.HERE/'paired'/sig;p.mkdir(parents=True,exist_ok=True)
    survey.d.write(p/f'{i}_{mode}.json',dict(index=i,signature=sig,original=survey.d.sha(path),rows=result,objects=lookup))
    print(i,[(list(z['differences']),z['gaps']) for z in result],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(test,sys.argv[1:]))
