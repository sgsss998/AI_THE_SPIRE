"""Attach the established single-discard chooser when a Liquid Memories queued under another card is reached."""
from dataclasses import replace
from uuid import uuid4
from silent_env.interface import InterfaceMismatch
from ...liquid_memories.single import session as single

def validate(e,f,old_discard,played,kind):
    raw=e._raw;env=e._source._env
    if f.done or f.page!='DELEGATED' or raw is not e._source._current or env.steps!=raw.engine_steps or f.engine_steps!=env.steps:
        raise InterfaceMismatch('Missing settled Liquid chooser')
    meta=raw.choice_metadata;cfg=meta['selection'];v=f.state.vector
    if (meta['packet_sha256']!=raw.packet_sha256 or cfg['task_name']!='LIQUID_MEMORIES_POTION' or not cfg['combat_select_active']
            or cfg['input_state']!=2 or cfg['pick_count']!=1 or cfg['multi_task'] or cfg['can_pick_zero'] or
            cfg['can_pick_any_number'] or raw.hand_order.active or raw.bindings):raise InterfaceMismatch('Different physical discard selection')
    hand,pile=single.objects(env);n=len(pile)
    if (not 2<=n<=60 or len(hand)>=10 or len(meta['choices'])!=n or len({x[1] for x in hand+pile})!=len(hand)+n
            or {i for i,b in enumerate(raw.backend_mask) if b}!=set(range(81,81+n))):raise InterfaceMismatch('Incomplete discard occurrence list')
    if kind=='WARCRY':
        if pile!=old_discard:raise InterfaceMismatch('Exhausting card unexpectedly entered the discard pile')
    elif (kind!='FORETHOUGHT' or pile[:-1]!=old_discard or pile[-1][1]!=played or pile[-1][3:6]!=(0,0,0)):
        raise InterfaceMismatch('New discard is not the tracked zero-cost Forethought')
    for i,(r,c) in enumerate(zip(meta['choices'],pile)):
        ref=r['source_ref'];k=322+6*i
        if (r['kind_name']!='CARD' or not r['legal'] or not r['described'] or r['slot']!=i or r['sim_action']!=81+i or
                (ref['container'],ref['public_slot'],ref['base_offset'])!=('bc.cards.discardPile',i,k) or
                r['card_identity']['observation_id']!=c[0] or r['parameters'][:2]!=(c[0],c[2]) or
                v[k:k+6]!=(1,c[0],c[2],0,0,1) or not env.is_valid(81+i)):raise InterfaceMismatch('Liquid grid item changed identity')
    e._single_memory=(raw,hand,pile);bits=tuple(110<=i<110+n for i in range(len(f.supported_actions)))
    e._current=replace(f,page=single.PAGE,frame_id=uuid4().hex,supported_actions=bits,policy_mask=bits,action_gaps=())
    return e._current
