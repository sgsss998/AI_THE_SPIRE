"""Branch at real card selection, preserve a physical discard, and compare deferred use versus drop."""
from hashlib import sha256
from dataclasses import replace
from . import source,edition,session
from ..act_two_registered_grids.paired import fork_test
from ... import episode
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

def path(e,s,f,i,first):
    _,r,_=source.inputs(i);n=r['first_semantic']['step'];seq=[first,*r['actions'][n:n+2]]
    states=[]
    for a in [*seq,None]:
        state=source.snap(e,f);state.update(vector=f.state.vector,ring=session.kernel().inspect(e._source._env));states.append(state)
        if a is not None:
            old=f;f=source.step(s,f,a);assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,a,f)
    return states

def run(i):
    p=source.HERE;job,r,_=source.inputs(i);n=r['first_semantic']['step'];e,s,f=source.replay(edition,job,r['actions'][:n-1])
    before=source.verify_registered(i);drink=fork_test(path,e,s,f,i,70);drop=fork_test(path,e,s,f,i,105);want=222 if i==4985 else 258
    q=session.kernel();real=q.inspect(e._source._env);assert (real['first'],real['next'],real['size'])==(49,50,1)
    assert drink[0]['vector']==drop[0]['vector']
    deltas=[[k for k,(x,y) in enumerate(zip(a['vector'],b['vector'],strict=True)) if x!=y] for a,b in zip(drink,drop,strict=True)]
    assert deltas[1]==deltas[2]==[3174] and drink[1]['pending'][1]==drink[2]['pending'][1]==want
    assert all(not any(v['pending']) for v in drop) and not any(drink[-1]['pending'])
    assert all(v['snapshot']['belt']==['Potion Slot','Potion Slot'] for v in [drink[1],drop[1]])
    assert drink[1]['hand']==drink[0]['hand']==drop[1]['hand'] and drink[1]['draw']==drink[0]['draw']==drop[1]['draw']
    assert drink[1]['rng']==drink[0]['rng']==drink[2]['rng']==drop[2]['rng']
    if i==4985:
        assert drink[-1]['task']['task_name']=='DISCOVERY' and drop[-1]['task'].get('task_name') is None
        assert [row[2] for row in drink[-1]['shown'][:3]]==['Blade Dance','Dodge and Roll','Reflex']
    else:
        assert len(drink[-1]['hand'])==len(drop[-1]['hand'])+3
        drawn=drink[-1]['hand'][-3:];assert drawn==list(reversed(drop[-1]['draw'][-3:]))
    negative=[]
    env=e._source._env;slot=0;wire=want//6;test=q.inspect(env)
    for label,st,sl,w in [('stale step',f.engine_steps-1,slot,wire),('out-of-range slot',f.engine_steps,5,wire),('different bottle',f.engine_steps,slot,999),('empty slot',f.engine_steps,1,wire)]:
        assert not q.normalize(env,st,sl,w) and q.inspect(env)==test;negative.append(label)
    assert session.request(e,f,70,'expired',f.action_version) is None;negative.append('expired frame')
    assert session.request(e,f,70,f.frame_id,'wrong') is None;negative.append('wrong version')
    assert session.request(e,f,True,f.frame_id,f.action_version) is None;negative.append('boolean')
    assert session.request(e,f,105,f.frame_id,f.action_version) is None;negative.append('discard must not tag')
    # The same packet recorded historically had an empty tag and triggered the existing transition audit.
    old=f;after=source.step(s,f,70)
    def mutated(v,tag):
        vals=list(v.state.vector);vals[3174]=tag;return replace(v,state=replace(v.state,vector=tuple(vals)))
    for label,wrong in [('missing original effect',0),('other potion',258 if want==222 else 222),('spurious target',want+1)]:
        issues=edition.checks.audit_transition(old,70,mutated(after,wrong))
        assert any(d['kind']==before['old'][0]['kind'] for d in issues);negative.append(label)
    assert not q.normalize(env,after.engine_steps,0,wire);negative.append('consumed bottle')
    base=deltas[1][0];assert base==3174 and real['first']==49
    for frames in (drink,drop):
        for row in frames:
            v=row.pop('vector');row['S']=sha256(episode.state_bytes(v)).hexdigest()
    source.campaign.write(p/f'BRANCH_{i}.json',dict(signature=edition.interface_signature().state_sha256,source=source.campaign.sha(p/f'SOURCE_{i}.json'),
        drink=drink,drop=drop,negative=negative,first_deltas=deltas[1],next_deltas=deltas[2],final_differences=len(deltas[-1])))
    print(i,len(negative),deltas[:3],flush=True)
if __name__=='__main__':
    for i in source.CASES:run(i)
