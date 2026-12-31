from . import diagnose as prior,candidate
from .fields import HERE
from concurrent.futures import ProcessPoolExecutor
import sys
def run(i):
    db=prior.original.direct.survey.d;p=HERE/f'ORIGINAL_{i}_present.json';native=db.read(p);c,a=prior.direct.inputs(i)
    e,s,f=prior.direct.prior.replay(candidate,c['job'],a[:-1]);lookup={};rows=[];births=[]
    for j,r in enumerate(native['rows']):
        if j:
            before=f;f=prior.direct.prior.step(s,f,a[-1]);assert not candidate.checks.audit_transition(before,a[-1],f)
            physical=prior.direct.prior.old.source.snapshot(e,f)
            for k,pile in zip(('hand','discard','draw','exhaust'),[*physical['piles'][:3],physical['exhaust']]):
                for pos,z in enumerate(r['witness'][k]):
                    if z[0] not in lookup and pos<len(pile):
                        m=pile[pos];face=physical['names'][m[0]-1]
                        # The medium spike slime's Flame Tackle creates one new Slimed at the end of the discard pile.
                        if k=='discard' and pos==len(pile)-1 and face==z[1]=='Slimed' and m[1] not in lookup.values() and 'SPIKE_SLIME_M_FLAME_TACKLE' in [b['move'] for b in native['setup']['actors']]:
                            lookup[z[0]]=m[1];births.append([k,pos,z[0],m[1]])
        assert not candidate.checks.audit_frame(f)
        dif,menu=prior.compare(e,f,r,lookup,j==0);rows.append(dict(step=f.engine_steps,menu=menu,differences=dif))
    sig=candidate.interface_signature().state_sha256;folder=HERE/'paired'/sig;folder.mkdir(exist_ok=True,parents=True)
    db.write(folder/f'{i}.json',dict(index=i,signature=sig,original=db.sha(p),rows=rows,uuid=lookup,births=births))
    print(i,[(r['step'],list(r['differences'])) for r in rows],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:])))
