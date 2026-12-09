"""Keep both adjacent physical frames and the causal sequence for every registered combat stop."""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import gzip,json,sys
from ... import campaign
from ..registered_reward_and_descendants import recheck,edition as parent
from ..following_combat.capture import replay,step,legal
from ..gremlin_thieves.probe import snapshot
from ...death_family import session as family
HERE=Path(__file__).resolve().parent
@lru_cache
def register():
    result=campaign.read(recheck.HERE/'RECHECK.json')
    jobs={c['job']['index']:c['job'] for c in recheck.registration()}
    subset={}
    for row in result['cases']:
        if row['page']=='DELEGATED' and 'death_boundary_unknown' in row['cause']:
            i=row['index'];file=recheck.HERE/'routes'/result['signature']/('%04d.json.gz'%i)
            assert campaign.sha(file)==row['trace'] and jobs[i]['seed']==row['seed']
            subset[i]=(jobs[i],json.loads(gzip.decompress(file.read_bytes())),row)
    assert len(subset)==30
    return subset
def public(f):
    v=dict(f['state_nonzero']);names={wire+1:key for key,wire in family.MONSTERS.items()}
    return [(j,names.get(int(v.get(a,0))),int(v.get(a+1,0)),int(v.get(a+2,0)),int(v.get(a+3,0))) for j in range(5) if v.get((a:=993+52*j),0)]
def preliminary():
    data=[]
    for i,(job,route,row) in register().items():
        stop=route['stop'];bef=public(stop['before']);aft=public(stop['after'])
        data.append(dict(index=i,seed=job['seed'],floor=row['floor'],action=stop['action'],before=bef,after=aft,
            new_deaths=[(m[0],m[1]) for m in aft if not m[2] and any(p[0:2]==m[0:2] and p[2] for p in bef)],
            already_dead=[(m[0],m[1]) for m in bef if not m[2]]))
    campaign.write(HERE/'PRELIMINARY.json',dict(source=campaign.sha(recheck.HERE/'RECHECK.json'),rows=data))
    for x in data:print(x['index'],x['action'],x['new_deaths'],x['already_dead'],[(z[1],z[2]) for z in x['after']],flush=True)
def inventory(e,f):
    z=snapshot(e,f);z.update(page=f.page,gaps=f.action_gaps,steps=f.engine_steps,packet=e._raw.packet_sha256,stats=list(f.state.vector[:6]),source_phase=f.state.vector[6:10],
        physical=[(b.policy_id,b.simulator_id,b.operation) for b in e._raw.bindings],names=e._source._backend.CARD_IDS)
    return z
def physical_rows(e):
    raw=family.r3.ordinary.observer().inspect(e._source._env)
    return [[m['id'],m['hp'],m['max'],m['block'],m['powers']] for m in raw.get('rows',[])]
def run(i):
    job,route,row=register()[i];path=HERE/'cases'/f'{i}.json'
    if path.is_file() and campaign.read(path)['route']==row['trace']:return
    e,s,f=replay(parent,job,[]);causes=[];forms=[];before=None
    for j,a in enumerate(route['actions']):
        v=f.state.vector
        in_room=v[3]==row['floor'] and v[7] and not f.done
        old=physical_rows(e) if in_room else []
        if j==len(route['actions'])-1:before=inventory(e,f)
        if old:
            b=next((b for b in e._raw.bindings if b.policy_id==a),None)
            binding=[b.operation,b.simulator_id] if b else None
            hand=snapshot(e,f)['piles'][0] if a<60 else []
            hand_names=[e._source._backend.CARD_IDS[c[0]-1] for c in hand]
        f=step(s,f,a)
        if old and f.state.vector[3]==row['floor'] and f.state.vector[7] and not f.done:
            now=physical_rows(e)
            if len(old)!=len(now) or any(o[:3]!=n[:3] and (o[0]!=n[0] or o[1]>0 and not n[1]) for o,n in zip(old,now)):
                causes.append(dict(step=j+1,action=a,binding=binding,hand=hand_names,before=old,after=now))
    after=inventory(e,f)
    def sparse(vec):return [[j,x] for j,x in enumerate(vec) if x]
    assert route['stop']['after']['state_nonzero']==sparse(f.state.vector) and not legal(f) and 'death_boundary_unknown' in f.action_gaps
    assert before['steps']==route['stop']['before']['engine_steps'] and after['steps']==route['stop']['after']['engine_steps']
    data=dict(index=i,job=job,signature=parent.interface_signature().state_sha256,route=row['trace'],steps=len(route['actions']),last=route['actions'][-1],
        causes=causes,before=before,after=after)
    campaign.write(path,json.loads(json.dumps(data,default=dict)))
    print(i,after['stats'][3],[(m[0],m[1]) for m in physical_rows(e)],flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['preliminary']:preliminary()
    else:
        for i in map(int,sys.argv[1:]) if sys.argv[1:] else register():run(i)
