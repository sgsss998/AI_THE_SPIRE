"""Recover the exact physical death and the move that led to it for a frozen historic subset."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from hashlib import sha256
import gzip,json
from functools import lru_cache
from ..following_combat.capture import step
from ...episode import fingerprint
from ...late_shops.courier.training import geometry
from ..gremlin_thieves.probe import snapshot
from ... import campaign,process_room_and_chest as v76
from ...late_shops.courier.training import campaign as runner

HERE=Path(__file__).parent
SOURCE=HERE.parent/'process-recheck-v57-10000-v76'
def register():
    files=sorted(SOURCE.glob('[0-9]*.json'),key=lambda x:int(x.stem))
    flagged=[]
    for f in files:
        r=campaign.read(f)['after']
        if r['cause'] and 'death_boundary_unknown' in r['cause']:flagged.append(int(f.stem))
    return dict(source=SOURCE.name,completed=len(files),completed_indices=[int(p.stem) for p in files],flagged=flagged,source_manifest=campaign.sha(SOURCE/'manifest.json'))

@lru_cache(maxsize=8)
def archive(shard):
    path=campaign.RUNS/'discovery-mix-10000-v57'/f'shard-{shard:04d}.jsonl.gz'
    with gzip.open(path,'rt') as f:return {r['seed']:r['actions'] for r in map(json.loads,f)}

def state(engine,frame):
    if frame.state.vector[7] and not frame.done:
        try:
            return snapshot(engine,frame)
        except ValueError as exc:
            if 'Battle state has changed' not in str(exc):raise
    return dict(scene=frame.state.vector[3:10],piles=[[]],rows={'rows':[],'input':0},public=[i for i,b in enumerate(frame.supported_actions) if b])

def physical(job,actions,n):
    p=job['process_rng'];e=v76.make_engine(process_words=p['initial_words'],purchase_sound=p['shop_pitch'])
    s=v76.make_session(e);f=s.reset(job['seed'])
    trace=sha256();frames=[];deaths=[];key=None
    for j,a in enumerate(actions[:n]):
        trace.update(fingerprint(f))
        if not f.supported_actions[a]:return None
        if j>=n-3:frames.append(dict(input=a,before=state(e,f)))
        old=f.state.vector;f=step(s,f,a);v=f.state.vector
        if j>=n-3:frames[-1]['after']=state(e,f)
        if v[7] and v[3:6]==old[3:6]:
            k=tuple(v[3:6])
            if k!=key:deaths=[];key=k
            for pos in range(5):
                h=993+52*pos
                if v[h] and v[h]==old[h] and v[h+2]==old[h+2] and old[h+1]>0 and v[h+1]==0:
                    deaths.append(dict(step=j+1,action=a,slot=pos,id=int(v[h]),before_hp=old[h+1],maximum=old[h+2],
                                       powers_before=old[h+10:h+52],powers_after=v[h+10:h+52]))
    trace.update(fingerprint(f))
    return frames,deaths,trace.hexdigest(),e._source._backend.CARD_IDS

def analyze(i):
    path=HERE/'cases'/f'{i}.json'
    if path.exists() and 'casualty_history' in campaign.read(path):return
    record=campaign.read(SOURCE/f'{i}.json');j=record['job'];expected=record['after'];n=expected['actions']
    inputs=archive(i//100)[j['seed']]
    got=physical(j,inputs,n) if len(inputs)>=n else None
    if not got or got[2]!=expected['trace']:
        with geometry.using(v76.interface_signature()):
            process=j['process_rng']
            result=runner.trial(j['seed'],j['strategy'],2000,runtime=v76,verify_repeat=False,
                                engine_config=dict(process_words=process['initial_words'],purchase_sound=process['shop_pitch']))
        assert result['trace_sha256']==expected['trace'], (i, result['reason'], expected['reason'])
        inputs=result['actions']
        got=physical(j,inputs,n)
    assert got and got[2]==expected['trace']
    frames,hist,trace,names=got
    row=frames[-1];old,new=row['before']['rows']['rows'],row['after']['rows']['rows']
    roster=[m['id'] for m in new]
    deaths=[(idx,m['id']) for idx,(pre,m) in enumerate(zip(old,new)) if pre['hp']>0 and m['hp']==0]
    a=row['input'];hand=row['before']['piles'][0];card=None
    if 10<=a<60 and (a-10)%10<len(hand):card=names[hand[(a-10)%10][0]-1]
    campaign.write(path,dict(index=i,job=j,prefix=inputs[:n],casualty_history=hist,source_trace=expected['trace'],source_sha=campaign.sha(SOURCE/f'{i}.json'),
        floor=expected['floor'],inputs=n,roster=roster,dead=deaths,action=a,card=card,frames=frames))
    print(i,','.join(roster),deaths,a,card,flush=True)

def catch(i):
    try:
        analyze(i)
        return i
    except Exception as exc:
        print('ERROR',i,type(exc).__name__,str(exc),flush=True)
        campaign.write(HERE/'errors'/f'{i}.json',dict(index=i,kind=type(exc).__name__,msg=str(exc)))
def run():
    journal=HERE/'REGISTERED.json'
    if not journal.exists():campaign.write(journal,register())
    ids=campaign.read(journal)['flagged']
    (HERE/'cases').mkdir(exist_ok=True)
    (HERE/'errors').mkdir(exist_ok=True)
    with ProcessPoolExecutor(2) as workers:
        finished=set(workers.map(catch,sorted(ids,key=lambda i:campaign.read(SOURCE/f'{i}.json')['after']['actions'])))
    missing=set(ids)-finished
    if missing:raise RuntimeError(f'Unreproduced registered entries: {sorted(missing)}')
if __name__=='__main__':run()
