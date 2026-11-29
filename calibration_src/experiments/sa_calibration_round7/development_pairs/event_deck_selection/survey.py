"""Replay retained development positions and extract the original engine card references."""
from pathlib import Path
from ..following_combat.capture import replay,step
from ... import campaign
from ..boss_reward_transition import edition
from ...grids import session as g
from ...deep_events.augmenter import session as transform
from ...grid_controls.inventory import pot
from ...shop_range.followup.effects import reader
from ..discovery_boundaries.smith import references
HERE=Path(__file__).resolve().parent
CASES=HERE.parent/'permanent_grids/cases'
IDS=(4053,4101,5204,5889,6273,7473,8016,9233,3629,3878,5693,7346,7593,8461,1902,3115,7700)

def one(i):
    entry=campaign.read(CASES/f'{i}.json')
    e,s,offer=replay(edition,entry['job'],entry['actions'][:-1])
    raw=e._raw;links=[(b.policy_id,b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='choose_event_option']
    f=step(s,offer,entry['actions'][-1]);v=f.state.vector;names=e._source._backend.CARD_IDS
    rows=g.witness().describe(e._source._env);cards=g.current_deck(e); belt=[int(j) for j in v[17:22]]
    r=dict(i=i,seed=entry['job']['seed'],page=f.page,links=links,area=v[3:10],old=offer.state.vector[:6],current=v[:6],task=rows['task'],option=entry['actions'][-1],deck=[(names[c-1],u,m,b) for c,u,m,b in cards],
           rows=rows['rows'],belt=belt,refs=references(e._current,e).state.vector[3114:3118],rng=reader().streams(e._source._env)[1],references=v[2683:2688],trials=[])
    for j,(cid,up,pos) in enumerate(rows['rows']):
        t=e._source._env.clone();k=81+j
        assert t.is_valid(k) and t.step(k)
        
        from experiments.wing_removal_640.session import observer
        after=observer().deck(t);w=tuple(map(int,t.observe()))
        r['trials'].append(dict(j=j,pos=pos,new=names[after[-1][0]-1],new_up=after[-1][1],resources=w[:4],refs=[k for k,c in enumerate(after) if c[3]],relics=[w[k:k+2] for k in range(32,112,2) if w[k]],rng=reader().streams(t)[1]))
    campaign.write(HERE/'samples'/f'{i}.json',r)
    print(i,f.page,rows['task'],len(rows['rows']),belt,flush=True)
if __name__=='__main__':
    import sys
    (HERE/'samples').mkdir(exist_ok=True)
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else IDS):
        if (CASES/f'{i}.json').exists():one(i)
