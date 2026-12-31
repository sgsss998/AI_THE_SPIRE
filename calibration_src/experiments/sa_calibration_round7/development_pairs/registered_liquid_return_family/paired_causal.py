"""Compare all decision-relevant fields, reporting real animation-dependent dead powers separately."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from . import source,edition,paired
from ..following_combat.capture import replay,step

def check(task):
    i,j=task;h=source.HERE;case=source.files.read(h/f'CASE_{i}.json')
    pos=case['actions'][1]-110 if j is None else j;discard=pos==-1
    cf=h/f'CAUSAL_{i}.json';path=h/f'ORIGINAL_CAUSAL_{i}_{pos}.json'
    trace=source.files.read(path);causal=source.files.read(cf)
    assert trace['source']==paired.RETAIL and trace['status']=='settled' and trace['causal']==source.files.sha(cf)
    job,old=source.original.registration(source.original.FOLDER/f'{i:04}.json.gz')
    actions=list(old['actions'][causal['start']:])
    if discard:actions=actions[:-2]+[105+case['actions'][0]-70]
    else:actions[-1]=110+pos
    assert len(trace['rows'])==len(actions)+1
    e,s,f=replay(edition,job,old['actions'][:causal['start']]);lookup={};result=[]
    for ix,r in enumerate(trace['rows']):
        if ix:
            a=actions[ix-1];assert f.supported_actions[a],(i,ix,a,f.action_gaps)
            post=step(s,f,a)
            assert not edition.checks.audit_transition(f,a,post)
            f=post
        assert not edition.checks.audit_frame(f)
        if ix:
            # The real medium slime creates Slimed in its turn. Bind new UUIDs only at creation,
            # before the status is shuffled or drawn. All original and simulator pile orders must agree.
            b=source.snapshot(e,f)
            for zone,model in zip(('hand','discard','draw','exhaust'),[*b['piles'][:3],b['exhaust']],strict=True):
                native=r['witness'][zone]
                for u,(uid,name,lv,cost,free) in enumerate(native):
                    if uid in lookup:continue
                    assert name=='Slimed' and actions[ix-1]==170 and len(model)==len(native)
                    candidate=model[u]
                    assert b['names'][candidate[0]-1]==name and candidate[1] not in lookup.values()
                    lookup[uid]=candidate[1]
        if ix==0 or ix>=len(actions)-(1 if discard else 2):
            diffs,menu=paired.compare(e,f,r,lookup,ix==0)
            timed=[]
            if 'enemy_slots' in diffs:
                m,n=diffs['enemy_slots'].values()
                for k,(real,sim) in enumerate(zip(n,m)):
                    if real[:8]==sim[:8] and not real[4] and real[-1]!=sim[-1]:
                        timed.append(dict(slot=k,original=real[-1],model=sim[-1]))
                if len(m)==len(n) and all(x==y or (not x[4] and x[:8]==y[:8]) for x,y in zip(m,n)):diffs.pop('enemy_slots')
            result.append(dict(step=f.engine_steps,action=r['command'],gaps=f.action_gaps,complete_native_actions=menu,differences=diffs,corpse_power_differences=timed))
    sig=edition.interface_signature().state_sha256;folder=h/'causal_paired'/sig;folder.mkdir(parents=True,exist_ok=True)
    source.files.write(folder/f'{i}_{pos}.json',dict(index=i,chosen=pos,source=source.files.sha(path),signature=sig,states=result,uuid_to_instance=lookup))
    return i,pos,[(list(r['differences']),r['corpse_power_differences']) for r in result]

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cases',nargs='+');p.add_argument('--workers',type=int,default=2);a=p.parse_args()
    with ProcessPoolExecutor(a.workers) as pool:
        for r in pool.map(check,[(int(x.split(':')[0]),int(x.split(':')[1]) if ':' in x else None) for x in a.cases]):print(r,flush=True)
