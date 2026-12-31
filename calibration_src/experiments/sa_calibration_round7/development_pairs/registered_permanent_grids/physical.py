"""Read the independent simulator's actual transformed cards and random words at each retained slot."""
from experiments.action193_grid.session import witness
from experiments.wing_removal_640.session import current_deck
from ...opening_edges.shrine.session import observer
from ...deep_events.wheel_relics.session import words
from .astrolabe_original import PLANS,ADVANCE
from ...death_family.thief_rewards.observation.build import build
from tempfile import TemporaryDirectory
from .capture import HERE,campaign,replay,edition

def run():
    c=campaign.read(HERE/'CASE_1178.json');e,s,f=replay(edition,c['job'],c['actions'])
    base=e._source._env;names=e._source._backend.CARD_IDS
    with TemporaryDirectory() as tmp:adjust=build(tmp,HERE/'controlled_rng.cpp','_r7_astro_counterfactual')
    rows={}
    for label,inputs in PLANS.items():
        selected=[]
        for pos in inputs:
            if pos in selected:selected.remove(pos)
            else:selected.append(pos)
        env=base.clone()
        adjust.advance(env,ADVANCE.get(label,0))
        for pos in selected:
            raw=witness().describe(env)
            slot=next(i for i,x in enumerate(raw['rows']) if x[2]==pos)
            assert env.is_valid(81+slot) and env.step(81+slot)
        v=env.observe()
        cards=[[names[int(v[k])-1],int(v[k+1])] for k in range(706,898,2) if v[k]]
        rows[label]=dict(inputs=inputs,selected=selected,deck=cards,end_rng=list(words(observer().audit(env)['all_rng'][6])))
        print(label,cards[-3:],rows[label]['end_rng'],flush=True)
    campaign.write(HERE/'ASTRO_PHYSICAL.json',dict(packet=e._raw.packet_sha256,branches=rows))
if __name__=='__main__':run()
