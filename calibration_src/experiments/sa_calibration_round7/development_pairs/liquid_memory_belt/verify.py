import gzip,json,sys
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from ...development_pairs.reward_recheck import survey
from ...grids.verify import step
from ...wall.verify import legal
from ...liquid_memories.single import session as single
from . import candidate,session

HERE=Path(__file__).resolve().parent
CASES={4000027:(280,19),4000047:(300,11),5000036:(353,12),8000016:(525,12)}

@lru_cache
def registration(seed):
    index,n=CASES[seed]
    lock=json.loads((HERE/'REGISTRATION.json').read_text())
    case=next(c for c in lock['registered_jobs'] if c['seed']==seed)
    job=case['process'];actions=case['prefix']
    assert index==case['registered_index']==job['index'] and job['seed']==seed and len(actions)==n
    folder=HERE.parents[1]/'regression'/case['replay_parent']
    manifest=folder/'process-manifest.json'
    if manifest.exists():
        assert sha256(manifest.read_bytes()).hexdigest()==lock['registration']
        assert json.loads(manifest.read_bytes())['jobs'][index]==job
    archive=HERE.parents[1]/'regression'/lock['old_edition']/'games.jsonl.gz'
    if archive.exists():
        assert sha256(archive.read_bytes()).hexdigest()==lock['source_archive']
        with gzip.open(archive,'rt') as stream:
            row=next(r for line in stream if (r:=json.loads(line))['seed']==seed)
        assert row['actions'][:n+1]==actions+[case['historical_action']]
    checkpoint=folder/'process-checkpoints'/f'{index:04d}.json.gz'
    if checkpoint.exists():
        row=json.load(gzip.open(checkpoint))['row']
        assert row['seed']==seed and row['actions'][:n]==actions
    return job,actions

def start(seed,edition):
    job,actions=registration(seed)
    e,s,f=survey.session(job,seed,edition)
    for a in actions:f=step(s,f,a)
    return e,s,f
def exercise(seed,mode,card):
    e,s,f=start(seed,candidate)
    before=list(legal(f));slot=next(j for j,id in enumerate(f.state.vector[17:22]) if id)
    wire=int(f.state.vector[17+slot]);name=session.POT[wire]
    h,p=single.objects(e._source._env)
    expected=set(range(110,110+len(p)))|{105+slot}|({70+slot} if name!='FAIRY_POTION' else set())
    assert set(before)==expected and f.policy_mask is not None and not f.action_gaps,(before,expected,f.action_gaps,e._current.page)
    first=f;hp0=f.state.vector[994]
    def foes(frame):
        return [[int(v) for v in frame.state.vector[start:start+7]] for start in range(993,1253,52) if frame.state.vector[start]]
    queue=None;other_state=None;pending_actions=None
    if mode!='keep':
        f=step(s,f,(70 if mode=='drink' else 105)+slot)
        assert f.page==single.PAGE and not f.action_gaps and not f.state.vector[17+slot] and single.objects(e._source._env)==(h,p)
        queue=list(f.state.vector[3173:3223]);assert queue.count(wire*6)==int(mode=='drink'),queue
        assert legal(f)==list(range(110,110+len(p))) and f.state.vector[994]==hp0
        masked=list(f.state.vector);masked[3173:3223]=[0]*50
        other_state=sha256(json.dumps(masked,separators=(',',':')).encode()).hexdigest()
        pending_actions=legal(f)
        assert not candidate.checks.audit_frame(f) and not candidate.checks.audit_transition(first,(70 if mode=='drink' else 105)+slot,f)
    after=step(s,f,110+card)
    assert not any(after.state.vector[3173:3223]) and after.engine_steps==f.engine_steps+1
    out=dict(seed=seed,slot=slot,name=name,index=card,mode=mode,initial_actions=before,enemies_before=foes(first),enemies_after=foes(after),grid=[list(c) for c in p],hand_before=h,queue=queue,non_queue_state=other_state,after_inventory_legal=pending_actions,original_hp=hp0,result_hp=after.state.vector[994],result=after.page,legal=legal(after))
    if after.state.vector[7]:
        hand,rest=single.objects(e._source._env);out.update(hand_after=hand,discard_after=rest)
        assert hand[:-1]==h and hand[-1]==(*p[card][:4],min(p[card][4],0),*p[card][5:]) and rest==p[:card]+p[card+1:]
        if mode=='drink' and name=='EXPLOSIVE_POTION':assert after.state.vector[994]==hp0-10
    else:
        assert mode=='drink' and name=='EXPLOSIVE_POTION' and after.page=='COMBAT_REWARD' and hp0<=10
    if name=='GAMBLERS_BREW' and mode=='drink':
        assert e._raw.choice_metadata['selection']['task_name']=='GAMBLE'
        assert 110 in legal(after) and 172 in legal(after)
        chosen=step(s,after,110);finish=step(s,chosen,172)
        out.update(gamble_picked=110,gamble_confirmed=172,final_page=finish.page,remaining_task=e._raw.choice_metadata['selection']['task_name'])
        assert finish.state.vector[7] and not e._raw.hand_order.active
    return out
def run():
    rows=[]
    for seed in CASES:
        _,_,old=start(seed,candidate.parent)
        assert old.page==single.PAGE and old.action_gaps==(session.GAP,)
        for i in range(len(legal(old))):
            for move in (('keep','discard') if seed==8000016 else ('keep','discard','drink')):
                rows.append(exercise(seed,move,i))
                print(seed,i,move,rows[-1]['result'],flush=True)
    for row in (r for r in rows if r['mode']=='drink'):
        dropped=next(r for r in rows if r['seed']==row['seed'] and r['index']==row['index'] and r['mode']=='discard')
        assert row['non_queue_state']==dropped['non_queue_state'] and row['after_inventory_legal']==dropped['after_inventory_legal']
        assert sum(a!=b for a,b in zip(row['queue'],dropped['queue'],strict=True))==1
    (HERE/'FIXED.json').write_text(json.dumps(dict(parent=candidate.parent.interface_signature().state_sha256,candidate=candidate.interface_signature().state_sha256,trials=rows),indent=2)+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:print(exercise(int(sys.argv[1]),sys.argv[2],int(sys.argv[3])))
    else:run()
