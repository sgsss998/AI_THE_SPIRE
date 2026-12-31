"""Match the real ordered transform pool, excluded card, obtain effects, survivors and final RNG."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..event_deck_selection import session as event
from ..registered_permanent_grids import kernel

@lru_cache
def library():
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'permanent.cpp'
        path.write_text(kernel.source_text()+'\n'+Path(__file__).with_name('transform.cpp').read_text())
        return kernel.build(tmp,path,'_r7_permanent_event_transform')

def expected(e,p,chosen):
    v=list(p.raw.raw_base)
    cards=p.cards;keys=list(range(len(cards)));rng=p.rng
    for occurrence in chosen:
        index=keys.index(occurrence)
        effects=SimpleNamespace(reader=lambda:SimpleNamespace(streams=lambda _:(None,rng)),Sequence=event.effects.Sequence)
        receipt=bind(event.receipt,effects=effects)
        item=SimpleNamespace(raw=SimpleNamespace(raw_base=v),positions=(index,),cards=cards,task=1)
        result=receipt(e,item,0)
        if result is None:return None
        old_size=len(cards);cards,stats,held,rng=result
        keys.pop(index)
        if len(cards)==old_size:keys.append(None)
        v[:3]=stats
        v[32:112]=[w for pair in held for w in pair]+[0]*(80-2*len(held))
    return cards,stats,held,rng

def locate(env,p,n,occurrence):
    witness=event.grid.witness().describe(env)
    if not witness['active'] or (witness['task'],witness['selected'],witness['required'])!=(1,n,p.required):return None
    matches=[81+j for j,(cid,up,pos) in enumerate(witness['rows'])
             if pos==occurrence and (cid+1,int(up))==p.cards[occurrence][:2]]
    return matches[0] if len(matches)==1 and env.is_valid(matches[0]) else None

def settle(e,p,chosen,commit=False):
    receipt=expected(e,p,chosen)
    if receipt is None:return False
    env=e._source._env if commit else e._source._env.clone()
    raw=p.raw;after=None
    for n,pos in enumerate(chosen):
        eid=locate(env,p,n,pos)
        if eid is None or not library().select(env,eid) or env.steps!=p.raw.engine_steps+1+n:return False
        if n==0 and len(chosen)==2 and (tuple(map(tuple,event.observer().deck(env)))!=p.cards or event.effects.reader().streams(env)[1]!=p.rng):return False
        if commit:raw,after=e._refresh(raw,eid)
    if not event.settles(env,receipt):return False
    if commit:
        if after is None or after.page!='DELEGATED' or after.state.vector[6]!=5:return False
        p.final_raw,p.mapped=raw,after
    return True

def options(e,p):
    if p.required==1:
        return tuple(j for j,pos in enumerate(p.positions) if settle(e,p,(pos,)))
    if p.selected is not None:
        first=p.positions[p.selected]
        return tuple(j for j,pos in enumerate(p.positions) if j==p.selected or settle(e,p,(first,pos)))
    # A first click and its undo are physical UI operations that consume no card or RNG.
    return tuple(range(len(p.positions)))
