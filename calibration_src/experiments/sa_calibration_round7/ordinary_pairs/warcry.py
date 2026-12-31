"""Drink or discard Ancient Potion during a physical Warcry preview, preserving the selected occurrence."""
from dataclasses import replace
from numbers import Integral
from experiments.policy_neow_cards.session import require
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ..combat_edges.last_stops.choices import session as picker
from ..selection_inventory.queued_drinks import session as potions
from ..shop_range.audit import POT,REL

def eligible(e,m):
    if m is None or m.task!='WARCRY' or m.layout is None or m.raw is not e._source._current or m.raw is not e._raw:
        return {}
    v=m.raw.raw_base
    if (m.raw.engine_steps!=e._source._env.steps or picker.cards(e)!=m.objects or v[26]!=20 or
            m.raw.choice_metadata['selection']['task_name']!='WARCRY' or not 1<=v[16]<=5 or
            any(v[17+int(v[16]):22]) or any(REL.get(w)=='TOY_ORNITHOPTER' for w in v[32:112:2] if w)):
        return {}
    return {j:POT.get(slot) for j,slot in enumerate(v[17:22]) if slot}

def install(engine):
    render=engine._remaining_choice_frame
    dispatch=engine.step
    def show(m):
        f=render(m)
        held=eligible(engine,m)
        slots={j for j,k in held.items() if k=='ANCIENT_POTION'}
        if not slots or f.page!=picker.HAND_PAGE or f.action_gaps!=('combat_selection_inventory_unverified',):
            return f
        actions={70+j for j in slots}|{105+j for j in slots}
        mask=tuple(ok or i in actions for i,ok in enumerate(f.supported_actions))
        complete=len(slots)==len(held)
        engine._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return engine._current
    def play(a,*,frame_id,action_version):
        with engine._lock:
            f=engine._current
            is_belt=isinstance(a,Integral) and not isinstance(a,bool) and (70<=a<75 or 105<=a<110)
            if not is_belt or not f or f.page!=picker.HAND_PAGE:
                return dispatch(a,frame_id=frame_id,action_version=action_version)
            m=engine._remaining_menu
            slot=a-(105 if a>=105 else 70)
            if eligible(engine,m).get(slot)!='ANCIENT_POTION':
                return dispatch(a,frame_id=frame_id,action_version=action_version)
            if f.frame_id!=frame_id:raise StaleFrameError('Warcry preview changed')
            if action_version!=f.action_version or not f.supported_actions[a]:
                raise InterfaceMismatch('Ancient Potion is unavailable')
            env=engine._source._env
            raw=m.raw
            wire=int(raw.raw_base[17+slot])
            drink=a<105
            potions.Kernel.apply(env,raw.engine_steps,int(raw.raw_base[26]),slot,wire,drink)
            if drink:engine._hand_potion_tags=True
            physical,after=engine._refresh(raw,50+5*slot if drink else 75+slot)
            expected=list(raw.raw_base);expected[17+slot]=0
            require(physical.raw_base==tuple(expected) and m.objects==picker.cards(engine),'Warcry physical cards or pending effects changed')
            m.raw=physical;m.base=after
            engine._remaining_menu=m
            return show(m)
    engine._remaining_choice_frame=show
    engine.step=play
    return engine
