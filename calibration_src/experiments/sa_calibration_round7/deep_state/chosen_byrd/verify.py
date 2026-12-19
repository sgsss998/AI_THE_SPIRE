from pathlib import Path
from ..gremlin_leader.verify import at,step
from ..natural.run import follow,read,write,replay
from ...death_family import session as family
from experiments.sa_calibration_round3.fresh.replay import model
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from . import candidate
HERE=Path(__file__).resolve().parent

def run():
    r=read(HERE/'OPENING.json');line=r['actions'];seed=r['seed']
    old=at(candidate.base,seed,line)[2];assert not any(old.supported_actions)
    e,s,f=at(candidate,seed,line);m=model(f,e);legal=[i for i,b in enumerate(f.supported_actions) if b]
    assert len(legal)>1 and 170 in legal and not any(20<=a<30 or 80<=a<85 for a in legal)
    raw=family.r3.ordinary.observer().inspect(e._source._env);assert raw['rows'][0]['id']=='BYRD' and raw['rows'][1]['id']=='CHOSEN'
    classes=dump(('monsters.city.Chosen','powers.FlightPower'));die=classes['monsters.city.Chosen']['die()V'];flight=next(v for k,v in classes['powers.FlightPower'].items() if k.startswith('calculateDamageTakenAmount'))
    assert 'AbstractMonster.die()V' in die[1] and 'CHOSEN_DEATH' in ''.join(die) and 'FCONST_2' in ''.join(flight) and 'FDIV' in ''.join(flight)
    nxt=step(s,f,next(a for a in legal if a!=170));assert nxt.state.vector[1046]==0
    route=follow(seed,-96,0,flavor=34,edition=candidate,explicit_actions=line,commit_choices=True)
    route['independent_replay']=replay(route);write(HERE/'NATURAL.json',route)
    write(HERE/'RESULT.json',dict(seed=seed,prefix=len(line),old=0,new=legal,physical=raw['rows'],retail=RETAIL,
        death_method=die,end=route['end'],inputs=len(route['actions']),peak=route['peak'],replay=True))
    print(legal,route['peak'],route['end'],len(route['actions']),flush=True)
if __name__=='__main__':run()
