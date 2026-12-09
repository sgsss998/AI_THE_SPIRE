"""Recover the first repeated physical shop state on the post-Match development route."""
from pathlib import Path
from .. import campaign,matching_relic_sets as edition
from ..deep_state.endgame_search import late_policy
from ..death_family.verify import to
from ..episode import option_row
from ..wall.verify import step,legal
from .matching import HERE

def main():
    baseline=campaign.read(HERE/'MATCH.json')
    seed=baseline['seed']
    route=late_policy.game(seed,edition=edition,cap=2000,verify=False,collect_keys=True)
    assert route['reason']=='cap' and route['end']['floor']==22
    cutoff=next(m['step'] for m in route['milestones'] if m['floor']==22 and m['page']=='SHOP_SCREEN')
    e,s,f=to(edition,seed,route['actions'][:cutoff])
    observations=[]
    for a in route['actions'][cutoff:cutoff+14]:
        obs=dict(page=f.page,step=f.engine_steps,aid=a,gold=f.state.vector[2],size=f.state.vector[22],
                 selected=f.state.vector[28],row=option_row(f.state.vector,a),rights=legal(f))
        observations.append(obs); f=step(s,f,a)
    campaign.write(HERE/'SHOP_LOOP.json',dict(seed=seed,edition=edition.__name__,before=route['actions'][:cutoff],
              known_steps=len(route['actions']),observations=observations))
    print([(m['page'],m['step'],m['aid'],m['row']) for m in observations],flush=True)
if __name__=='__main__':main()
