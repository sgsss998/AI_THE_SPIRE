from pathlib import Path
from . import offers_candidate as candidate
from ..gremlin_leader.verify import at,step
from ..natural.run import read,write,follow,replay
from experiments.sa_calibration_round3.fresh.replay import model
from silent_env.observation import schema
HERE=Path(__file__).resolve().parent

def run():
    r=read(HERE.parent/'gremlin_summons/pot-floor28.json');line=r['actions'];seed=r['seed'];result=[]
    old=at(candidate.base,seed,line)[2];assert not any(old.supported_actions)
    for action in (110,111,112,177):
        e,s,f=at(candidate,seed,line);before=model(f,e);v=f.state.vector
        assert [i for i,b in enumerate(f.supported_actions) if b]==[110,111,112,177]
        faces=[e._source._backend.CARD_IDS[int(v[323+6*i])-1] for i in range(3)]
        nf=step(s,f,action);after=model(nf,e)
        selected=None if action==177 else faces[action-110]
        assert after['hand']==before['hand']+([[selected,0]] if selected else [])
        if selected:assert after['hand_cost_playable_target'][-1][0]==0
        result.append(dict(action=action,card=selected,after=after['hand']))
    route=follow(seed,-52,0,flavor=34,edition=candidate,explicit_actions=line);route['independent_replay']=replay(route)
    write(HERE/'OFFER_ROUTE.json',route)
    write(HERE/'OFFERS.json',dict(seed=seed,previous_steps=len(line),before_hand=before['hand'],cards=faces,
          branches=result,steps=len(route['actions']),peak=route['peak'],end=route['end'],replay=True))
    print(faces,route['peak'],route['end'],len(route['actions']),flush=True)
if __name__=='__main__':run()
