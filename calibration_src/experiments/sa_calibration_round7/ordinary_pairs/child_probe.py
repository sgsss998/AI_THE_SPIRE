"""Replay the two physical split boundaries and all available storage targets."""
from types import SimpleNamespace
from .. import campaign,physical_cards_and_bronze as runtime
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..bonfire_colorless.mixed_hand import held
from . import child_split as fix

def make_session(engine):
    return fix.attach(runtime.make_session(engine),engine)

def run():
    beta=SimpleNamespace(make_engine=runtime.make_engine,make_session=make_session)
    outcomes=[]
    for seed in (6694015129138456948,7585157208640538230):
        prefix=campaign.read(campaign.HERE/'development_pairs'/'remaining-v67'/f'{seed}.json')['actions']
        e,s,f=to(beta,seed,prefix)
        layer=s
        while not isinstance(layer,fix.original.ordinary.r3.TransitionSession):
            layer=next(vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer))
        pages=layer.pages;fr=pages._source
        print(seed,legal(f),f.action_gaps,'underlying',legal(fr),fr.action_gaps,'lineage',getattr(e,'_r7_following_split',None),
              'native',getattr(e,'_r7_native_slimes',None),'hand',dict(e._raw.choice_metadata['selection']),
              'raw',[b.policy_id for b in e._raw.bindings],'flags',bool(e._raw.hand_order.active),flush=True)
        if not legal(f):continue
        before=fix.original.HOUSE.ROWS(f.state.vector)
        assert f.state.vector[1770]==5 and before[3][0]==fix.original.HOUSE.PARENT
        reverse={fix.original.target_id(b.policy_id,fix.original.ORDERS[0]):b.simulator_id for b in e._raw.bindings}
        drops={a for a in legal(f) if 105<=a<110 and a not in reverse}
        drinks={a for a in legal(f) if 70<=a<75 and a not in reverse}
        assert set(reverse)|drops|drinks==set(legal(f))
        paths=[]
        for a in legal(f):
            other,session,first=to(beta,seed,prefix)
            low=other._source._env.clone()
            if a in drops:
                slot=a-105;backing=75+slot
                fix.belt.kernel().apply(low,first.engine_steps,int(first.state.vector[26]),slot,int(first.state.vector[17+slot]),False)
            elif a in drinks:
                slot=a-70;backing=50+5*slot
                held.kernel().drink(low,first.engine_steps,slot,int(first.state.vector[17+slot]))
            else:
                backing=reverse[a]
                assert low.is_valid(backing) and low.step(backing)
            new=step(session,first,a)
            assert tuple(low.observe())==other._source._current.raw_base
            paths.append(dict(action=a,physical_input=backing,next_page=new.page,legal_next=legal(new)))
        outcomes.append(dict(seed=seed,boss_positions=[(r[0],r[1],r[2]) for r in before],paths=paths,outstanding=f.action_gaps))
    if outcomes:
        campaign.write(campaign.HERE/'ordinary_pairs'/'CHILDREN.json',dict(reference=runtime.__name__,results=outcomes))
if __name__=='__main__':run()
