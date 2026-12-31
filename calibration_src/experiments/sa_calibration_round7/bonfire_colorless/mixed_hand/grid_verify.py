from . import examples,secret_belt
from ... import timed_inventory as old
from ...grids.verify import step
from ..verify import keys
from experiments.sa_calibration_round6.reference import write
from ...combat_edges.last_stops.choices.session import cards
from concurrent.futures import ProcessPoolExecutor
class Edition:
    make_session=staticmethod(old.make_session)
    @staticmethod
    def make_engine():return secret_belt.install(old.make_engine())
def branch(spec):
    name,mode,j,pick=spec;seed,offset=examples.JOBS[name];e,s,f=examples.at(seed,offset,Edition)
    menu=keys(f);print(name,mode,j,menu,f.action_gaps,flush=True)
    assert f.policy_mask==f.supported_actions and not f.action_gaps
    bases=[(i,b) for i,b in enumerate(menu) if 70<=b<110 and ((b>=105)==(mode=='discard'))];action=bases[j][1]
    before=f;piles=cards(e);r=e._r7_skill_grid;f=step(s,f,action)
    assert cards(e)==piles and f.page==before.page and not any(f.state.vector[17:22]) and not f.action_gaps
    assert e._r7_skill_grid[2]==r[2]
    pos=r[2][pick];end=step(s,f,110+pick)
    assert cards(e)[0]==piles[0]+(piles[2][pos],) and cards(e)[2]==piles[2][:pos]+piles[2][pos+1:]
    assert not any(end.state.vector[3173:3223])
    if mode=='drink':
        effect=int(before.state.vector[17+(1 if name=='skill' else 0)])*6
        if name=='attack':
            target=(action-75)//5
            assert f.state.vector[3173:3223].count(effect+1+target)==1
            assert int(end.state.vector[1011+52*target])-int(before.state.vector[1011+52*target])==6
        else:
            assert f.state.vector[3173:3223].count(effect)==1 and end.state.vector[989]==before.state.vector[989]+1
    else:
        assert not any(f.state.vector[3173:3223])
    return dict(seed=seed,step=offset,original_actions=menu,bottle=action,draw_row=pick,physical_position=pos,new_hand=cards(e)[0],
        before_powers=before.state.vector[905:993],after_powers=end.state.vector[905:993],
        before_enemies=before.state.vector[993:1253],after_enemies=end.state.vector[993:1253],
        pending=f.state.vector[3173:3223],after_queue=end.state.vector[3173:3223],success=True)
def run():
    cases=[(name,mode,t,pick) for name,n in [('attack',4),('skill',2)] for mode in ('drink','discard') for t in range(2 if name=='attack' and mode=='drink' else 1) for pick in range(n)]
    with ProcessPoolExecutor(2) as p:results=list(p.map(branch,cases))
    write(examples.HERE/'GRID_RESULT.json',results)
if __name__=='__main__':run()
