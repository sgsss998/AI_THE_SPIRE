from hashlib import sha256
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ... import episode
from ...event_results import verify as original_upgrades
from ...death_family.verify import to,step,deep
from ...event_results.session import deck,relics,TYPES
from . import survey,box
from .skills import candidate

def run():
    records=survey.gather();out=[]
    for seed in (2000065,3000066,7000059):
        src=next(r for r in records if r['seed']==seed);e,s,before=to(candidate,seed,src['actions'][:-1]);f=step(s,before,src['actions'][-1])
        assert deep.allowed(f)
        row=dict(seed=seed,prefix=src['actions'],prior=before.page,actions=deep.allowed(f),after=episode.snapshot(f))
        if seed==7000059:
            v,w=before.state.vector,f.state.vector
            eligible=[i for i,(cid,upgrade) in enumerate(deck(v)) if not upgrade and TYPES[str(cid-1)]=='SKILL']
            got=[i for i,(a,b) in enumerate(zip(deck(v),deck(w))) if a!=b]
            checked=dict(seed=seed,floor=int(v[3]),eligible=eligible,actual_upgraded=got,passed=True)
            original_upgrades.original_upgrades([checked]);assert checked['original_java_upgraded']==got
            following=step(s,f,110)
            assert following.state.vector[6]==5 and following.engine_steps==f.engine_steps and deck(following.state.vector)==deck(w)
            assert w[:3]==v[:3] and deck(w)[-1]==(box.event.REGRET,0)
            row.update(original_java=checked,gained_relic=relics(w)[-1],after_leave=episode.snapshot(following))
            old=tuple(v);forged=list(w);forged[706+2*got[0]+1]=0
            assert box.result(old,forged,seed) is None
        end=episode.trial(seed,'fixed',runtime=candidate,cap=1500,verify_repeat=True)
        assert end['determinism']['matched'];row['end']={k:end[k] for k in ('reason','page','engine_floor','cause','determinism')};out.append(row)
    receipts={}
    for name in ('WarPaint','Whetstone'):
        cl='relics.'+name;code='\n'.join(dump((cl+'#onEquip',))[cl]['onEquip()V'])
        assert all(k in code for k in ('canUpgrade','miscRng','randomLong','Collections.shuffle','.upgrade'))
        receipts[cl]=sha256(code.encode()).hexdigest()
    return dict(rows=out,retail=RETAIL,methods=receipts)
if __name__=='__main__':
    data=run();survey.disk.write(survey.HERE/'FIXED.json',data);print([r['end'] for r in data['rows']])
