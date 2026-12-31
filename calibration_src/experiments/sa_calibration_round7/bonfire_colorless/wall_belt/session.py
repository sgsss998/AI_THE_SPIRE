"""Certify the actual discard-only bottles during Living Wall's checked removal."""
from dataclasses import replace
from experiments.reward_mask_parity193.session import POTION_IDS,OUTSIDE
from experiments.wing_removal_640.session import candidates,current_deck
from ...wall.session import PAGES,WALL

def checked(e,f):
    if f.action_gaps!=('wall_potion_controls_unverified',) or f.page not in PAGES.values():return False
    v=f.state.vector;r=e._wing;raw=e._raw;done=r.map is not None
    if (r.offer.state.vector[9]!=WALL or raw is not e._source._current or raw is not (r.final_raw if done else r.raw)
        or raw.engine_steps!=f.engine_steps or v[16:22]!=raw.raw_base[16:22] or not 1<=v[16]<=5
        or any(v[17+int(v[16]):22]) or any(n not in POTION_IDS-OUTSIDE for n in v[17:22] if n)):
        return False
    drops={105+j for j,n in enumerate(v[17:22]) if n}
    if not all(raw.backend_mask[75+a-105] and any((b.policy_id,b.simulator_id,b.operation)==(a,75+a-105,'fixed') for b in raw.bindings) for a in drops):
        return False
    if done:
        if (f.page!='WALL_REMOVE_LEAVE' or r.selected is None or current_deck(e)!=r.cards[:r.positions[r.selected]]+r.cards[r.positions[r.selected]+1:]):return False
        buttons={110}
    else:
        if (current_deck(e)!=r.cards or candidates(e,r.base,raw,r.cards)!=r.positions
                or tuple(203+i for i in r.positions)!=v[2684:2684+len(r.positions)]):
            return False
        if r.selected is None:
            if f.page!='WALL_REMOVE_GRID':return False
            buttons=set(range(110,110+len(r.positions)))
        else:
            if f.page!='WALL_REMOVE_PREVIEW' or v[28]!=1 or not v[325+r.selected*6]:return False
            buttons={172,173}
    return {i for i,on in enumerate(f.supported_actions) if on}==buttons|drops

def install(engine):
    prior=engine._wing_page
    def page(base,values,name,actions):
        f=prior(base,values,name,actions)
        if not checked(engine,f):return f
        engine._current=replace(f,policy_mask=f.supported_actions,action_gaps=())
        return engine._current
    engine._wing_page=page
    return engine
