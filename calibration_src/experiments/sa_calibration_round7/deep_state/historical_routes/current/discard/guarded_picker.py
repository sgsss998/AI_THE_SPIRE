"""Restore a stationary physical dagger fight's discard grid and the carried Poison Potion targets."""
from dataclasses import replace
from .....selection_inventory.remaining_belt import session as bottles
from . import session as old
def attach(owner):
    layer=owner
    while not isinstance(layer,old.fight.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner','_owner') if k in vars(layer)),None)
        if layer is None:raise RuntimeError('Missing physical combat session')
    pages=layer.pages;original=pages._publish
    if pages._source is not None:raise RuntimeError('Attach before reset')
    def publish(f):
        before=pages._source;out=original(f);v=f.state.vector
        if (before is None or f.done or f.page!='DELEGATED' or v[4:9]!=(3,20,9,1,4) or before.state.vector[3:10]!=v[3:10]
            or f.action_gaps or f.policy_mask!=f.supported_actions or out.action_gaps!=('death_boundary_unknown',) or any(out.supported_actions)):return out
        e=pages._backing;raw=e._raw;core=e._source._env;w=old.snake(e,f,allow_seven=True)
        if (not w or w['input']!=2 or not 1<=w['queue']<=3 or w['card_queue'] or not raw.hand_order.active
            or raw.choice_metadata['selection']['task_name']!='DISCARD' or not raw.choice_metadata['selection']['multi_task']):return out
        if tuple(raw.raw_base[17:22])!=v[17:22] or len(raw.hand_order.all)!=len(set(raw.hand_order.all)):return out
        moves={a for a,on in enumerate(f.supported_actions) if on};physical={b.policy_id for b in raw.bindings}
        if any(v[17:22]):
            if {old.POT.get(wire) for wire in v[17:22] if wire}!={'POISON_POTION'}:return out
            rights=bottles.menu(f,raw)
            if rights is None or not rights[2] or moves!=physical|rights[0]|rights[1]:return out
        elif moves!=physical:return out
        hand=replace(f,supported_actions=tuple(i in physical for i in range(len(f.supported_actions))))
        if not old.fight.checked_bindings(hand,raw,core,set(),True):return out
        pages.phase=old.fight.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
