"""Check each new bottle against its real use method and against drinking versus dropping it."""
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from .. import verify_belt as prior,belt
from ...campaign import write
from ...triage import rows
from ...wall.verify import legal,step
from ...shop_range.audit import REL
from . import candidate,session
HERE=Path(__file__).resolve().parent

def branch(seed,inputs,index,slot,drink):
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(seed)
    for a in inputs[:index]:f=step(s,f,a)
    panel=f;fp=f.state.vector;aid=(70 if drink else 105)+slot
    if aid not in legal(f):return None
    f=step(s,f,aid);pending=f.state.vector;assert pending[17+slot]==0
    remainder=list(fp[:-150]);remainder[17+slot]=0
    delta=[j for j,(x,y) in enumerate(zip(remainder,pending[:-150])) if x!=y]
    # Re-taking an observation clears the previous frame's transient power on a permanently dead body.
    for j in delta:
        monster=(j-993)//52;start=993+monster*52
        assert 0<=monster<5 and j>=start+10 and not fp[start+1] and fp[start+4] and not pending[j],(seed,index,j)

    assert fp[-100:]==pending[-100:]
    receipt=[]
    for _ in range(12):
        choices=legal(f);a=172 if 172 in choices else 110
        assert a in choices,(seed,index,choices)
        f=step(s,f,a);receipt.append(a)
        if a==172:break
    return dict(pending=pending,post=f.state.vector,steps=receipt,page=f.page,base=fp,mask=panel.supported_actions)


def check_one(job):
    row,obs=job;seed=row['seed'];checked=[]
    for pocket,ctype,i,slot in obs:
        use=branch(seed,row['actions'],i,slot,True);drop=branch(seed,row['actions'],i,slot,False)
        if use is None:
            checked.append(dict(seed=seed,index=i,potion=pocket,unsupported=True));continue
        assert drop and use['steps']==drop['steps'] and use['pending'][:-150]==drop['pending'][:-150]
        wire=int(use['base'][17+slot]);queued=[c for c in use['pending'][-150:-100] if c]
        wanted=[wire*6]+([wire*6+1] if pocket in ('FLEX_POTION','SPEED_POTION') else [])
        assert queued==wanted,(pocket,queued,wanted)
        coord,power=session.EFFECTS[pocket];v=drop['post'];w=use['post']
        bark=any(REL.get(int(k))=='SACRED_BARK' for k in use['base'][32:112:2] if k)
        potency=power*(2 if bark else 1)
        assert w[coord]==v[coord]+potency,(seed,i,pocket,coord,v[coord],w[coord],potency)
        status=None
        if pocket in ('FLEX_POTION','SPEED_POTION'):
            debit=920 if pocket=='FLEX_POTION' else 919
            if use['base'][989]>0:assert (w[989],w[debit])==(v[989]-1,v[debit])
            else:assert w[debit]==v[debit]+potency
            status=dict(artifact=[v[989],w[989]],turn_end_debit=[v[debit],w[debit]])
        checked.append(dict(seed=seed,index=i,potion=pocket,slot=slot,selected=ctype,action=70+slot,controls=use['steps'],
            live_queue=queued,direct_attribute=coord,discard_after=v[coord],drink_after=w[coord],sacred_bark=bark,turn_end=status))
    return checked


def main():
    obs=json.loads((HERE.parent/'ALL_HANDS.json').read_text());legal_bits={(r['seed'],v['index']):v['legal'] for r in obs['with_hand'] for v in r['observations']}
    old=json.loads((HERE.parent/'BELT.json').read_text());groups=Counter();subset={}
    data={r['seed']:r for _,r in rows(prior.survey.RUNS/'discovery-300-v34')}
    for r in old['rows']:
        for c in r['cases']:
            if c['new_full']:continue
            i=c['index'];seed=r['seed']
            for slot,name in enumerate(c['belt']):
                if name not in session.POTIONS:continue
                groups[name]+=1
                # Include several independent seeds and both empty and occupied selection frames.
                chosen=bool(c['page']=='SETUP_HAND' or 172 in legal_bits.get((seed,i),()))
                key=(name,chosen)
                keep=subset.setdefault(key,[])
                if all(v[0]!=seed for v in keep) and len(keep)<2:keep.append((seed,i,slot))
    by_seed={}
    for (potion,selected),samples in subset.items():
        for seed,i,slot in samples:by_seed.setdefault(seed,[]).append((potion,selected,i,slot))
    with ProcessPoolExecutor(3) as workers:result=list(workers.map(check_one,[(data[s],tests) for s,tests in by_seed.items()]))
    trials=sum(result,[]);covered={t['potion'] for t in trials if not t.get('unsupported')};assert covered==session.POTIONS
    write(HERE/'RESULT.json',dict(original_rules='ORIGINAL.json',old_partial=273,occurrences=groups,physical_use_vs_drop=trials))
    print(groups,len(trials))
if __name__=='__main__':main()
