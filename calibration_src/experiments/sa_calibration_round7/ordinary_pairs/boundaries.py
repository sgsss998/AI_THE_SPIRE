"""Recover predecessor and successor physical states for unresolved discovery and corpse inputs."""
from .. import campaign, complete_ordinary_parties as edition
from ..death_family.session import r3,STATUS
from ..death_family.verify import to,step
from ..shop_range.audit import REL,POT
from ..wall.verify import legal
from ..combat_edges.last_stops.choices import session as choice
from .verify import SAMPLES

def physical(engine,frame):
    raw=engine._raw;v=frame.state.vector
    w=r3.ordinary.observer().inspect(engine._source._env)
    if not w['in_battle']:return None
    values=raw.raw_base
    cards=choice.cards(engine)
    return dict(page=frame.page,rights=legal(frame),gaps=frame.action_gaps,
        resources=list(v[898:910]),belt=[POT.get(i) for i in v[17:22]],hand=cards[0],extra_piles=cards[1:],
        public_rows=[list(z[:10])+[{n:z[j] for n,j in STATUS.items() if z[j]}] for z in r3.ordinary.rows(v) if z[0]],
        raw_rows=[list(z[:10])+[{n:z[j] for n,j in STATUS.items() if z[j]}] for z in r3.ordinary.rows(values) if z[0]],
        actor=w,selection=dict(raw.choice_metadata['selection']),raw_rights=[[b.policy_id,b.simulator_id,b.operation] for b in raw.bindings])

def run():
    blocked=[7585157208640538230,6694015129138456948,3954898568915420294,983492775465905875,7649399104861861797]
    for seed in blocked:
        case=campaign.read(SAMPLES/f'{seed}.json');prefix=case['actions'];e,s,f=to(edition,seed,prefix[:-4])
        history=[physical(e,f)]
        for a in prefix[-4:]:
            f=step(s,f,a);history.append(physical(e,f))
        campaign.write(campaign.HERE/'ordinary_pairs'/'observed'/f'{seed}.json',
            dict(seed=seed,actions=prefix[-4:],history=history,prior_count=len(prefix)-4))
        print(seed,prefix[-4:],[[(z[0],z[1],z[2],z[-1]) for z in h['raw_rows']] for h in history[-2:]],flush=True)
if __name__=='__main__':run()
