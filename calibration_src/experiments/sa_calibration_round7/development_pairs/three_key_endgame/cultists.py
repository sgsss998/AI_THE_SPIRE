"""Read the natural F50 failure before testing the real two-bottle rules."""
from .source import HERE,edition,sim,campaign,current
from ...deep_state.historical_routes.current.awakened import session as awake
from ...combat_edges.last_stops.choices.session import cards
from ...event_results.session import relics
from ...shop_range.audit import REL
from ..fixed_hand_bottles.session import reader
from ...deep_state.historical_routes.current.build_paths.panache import counter
def recover():
    g=campaign.read(HERE/'saved-dex-51.json');e,s,f=sim.at(edition,g['seed'],g['actions']);r=e._raw;v=f.state.vector
    raw=e._source._env;obj=cards(e);ids=e._source._backend.CARD_IDS
    w=awake.fight.r3.ordinary.observer().inspect(raw)
    faces=lambda seq:[[ids[c[0]-1],*c[1:]] for c in seq]
    def snap(z):
        return dict(page=z.page,legal=[i for i,b in enumerate(z.supported_actions) if b],gaps=z.action_gaps)
    states={}
    node=s
    while node is not None:
        if isinstance(node,awake.fight.r3.TransitionSession):
            pages=node.pages;states['owner']={k:snap(val) for k,val in vars(pages).items() if hasattr(val,'supported_actions')}
            break
        node=next((vars(node)[k] for k in ('delegate','owner','base','_owner') if k in vars(node)),None)
    result=dict(seed=g['seed'],route='saved-dex-51.json',index=len(g['actions']),state=current(e,f),raw=tuple(r.raw_base),
                entities=w,packet=r.packet_sha256,source_rows=states,stats=v[:5],held=[(REL[k],int(n)-1) for k,n in relics(v)],
                hand=faces(obj[0]),discard=faces(obj[1]),draw=faces(obj[2]),exhaust=faces(reader().exhaust(raw)),
                legit=[(b.policy_id,b.simulator_id,b.operation) for b in r.bindings],
                attack_rows=[list(v[j:j+52]) for j in (993,1045,1097)],panache=counter.observer().read(raw,f.engine_steps))
    campaign.write(HERE/'CULTIST_POSITION.json',result)
    print(states,w,[(b.policy_id,b.simulator_id) for b in r.bindings],flush=True)
if __name__=='__main__':recover()
