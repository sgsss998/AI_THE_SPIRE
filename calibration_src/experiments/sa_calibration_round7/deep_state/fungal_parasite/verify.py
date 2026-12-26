from pathlib import Path
from copy import deepcopy
from ..gremlin_leader.verify import at,route,step
from ..natural.run import follow,replay,write
from ..gremlin_leader import exploration as old
from . import candidate,session
from silent_env.observation import schema
from ...death_family import session as family
from experiments.sa_calibration_round3.fresh.replay import model
from experiments.sa_calibration_round6.reference import read
HERE=Path(__file__).resolve().parent

def run():
    src,line,_=route('depth-31.json');seed=src['seed']
    e0,s0,oldf=at(old,seed,line);assert not any(oldf.supported_actions)
    e,s,f=at(candidate,seed,line[:-1]);before=model(f,e);v=f.state.vector
    player=next(b for b in schema()['base_blocks'] if b['name']=='player');vulnerable=player['offset']+13
    initial_vulnerability=v[vulnerable];initial_damage=v[1001];potion_line=line[-1];f=step(s,f,potion_line)
    assert (initial_vulnerability,f.state.vector[vulnerable],initial_damage,f.state.vector[1001])==(0,2,21,31)
    assert read(HERE/'RETAIL.json')['original_damage']==[initial_damage,f.state.vector[1001]]
    m=model(f,e);w=family.r3.ordinary.observer().inspect(e._source._env)
    checked=[]
    for key,value in (('physical_order',[1,0]),('has_horn',True),('undecided',False),('card_queue',1)):
        stale=deepcopy(w);stale[key]=value;assert not session.corpse(f,stale);checked.append(key)
    legal=[i for i,b in enumerate(f.supported_actions) if b];assert len(legal)>1 and 170 in legal
    assert not set(legal)&(set(range(20,30))|set(range(80,85)))
    assert m['enemies'][0][0]=='shelledparasite' and m['enemies'][1][1]==0
    next_action=next(a for a in legal if 10<=a<20)
    next_f=step(s,f,next_action)
    assert next_f.state.vector[1045+family.STATUS['SPORE_CLOUD']]==0
    new=follow(seed,-70,0,cap=1500,flavor=34,edition=candidate,explicit_actions=line)
    new['independent_replay']=replay(new);write(HERE/'NATURAL.json',new)
    write(HERE/'RESULT.json',dict(seed=seed,old_actions=sum(oldf.supported_actions),corrected_actions=legal,
        trigger=potion_line,vulnerability=[initial_vulnerability,f.state.vector[vulnerable]],damage=[initial_damage,f.state.vector[1001]],prior=before,after=m,selected=next_action,following=model(next_f,e),negative_checks=checked,
        continued=dict(floor=new['peak'],end=new['end'],replay=new['independent_replay'],inputs=len(new['actions']))))
    print(legal,new['peak'],new['reason'],new['end']['hp'])
if __name__=='__main__':run()
