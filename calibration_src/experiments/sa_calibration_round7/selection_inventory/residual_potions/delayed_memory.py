"""Reuse the existing original discard-row executor when a hand confirmation released a held memory potion."""
from dataclasses import replace
from uuid import uuid4
from ...liquid_memories.single import session as single
from . import effects

def physical_offer(engine,frame):
    raw=engine._source._current;env=engine._source._env
    if (raw is not engine._raw or raw.engine_steps!=frame.engine_steps or env.steps!=raw.engine_steps
        or frame.page!='DELEGATED' or frame.done or any(frame.supported_actions)):return None
    info=raw.choice_metadata;sel=info['selection'];v=frame.state.vector
    if (info['packet_sha256']!=raw.packet_sha256 or sel['task_name']!='LIQUID_MEMORIES_POTION' or sel['pick_count']!=1
        or not sel['combat_select_active'] or sel['multi_task'] or sel['can_pick_zero'] or sel['can_pick_any_number']
        or sel['input_state']!=2 or raw.hand_order.active or raw.bindings or single.BARK in v[32:112:2]):return None
    hand,pile=single.objects(env);n=len(pile);choices=info['choices']
    if (not 2<=n<=60 or len(hand)>=10 or len(choices)!=n or len({c[1] for c in hand+pile})!=len(hand)+n or
        {i for i,b in enumerate(raw.backend_mask) if b}!=set(range(81,81+n))):return None
    for i,(r,c) in enumerate(zip(choices,pile)):
        ref=r['source_ref'];k=322+6*i
        if (r['kind_name']!='CARD' or not r['legal'] or not r['described'] or r['slot']!=i or r['sim_action']!=81+i
            or ref['container']!='bc.cards.discardPile' or ref['public_slot']!=i or ref['base_offset']!=k
            or r['card_identity']['observation_id']!=c[0] or r['parameters'][:2]!=(c[0],c[2])
            or v[k:k+6]!=(1,c[0],c[2],0,0,1) or not env.is_valid(81+i)):return None
    return raw,hand,pile

class SettledMemory:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            before=self._current;pending=False
            if (before and action_id==172 and before.page in ('DELEGATED','SETUP_HAND') and before.state.vector[7]
                and getattr(self,'_hand_potion_tags',False) and single.BARK not in before.state.vector[32:112:2]):
                pending=single.POTION*6 in effects.kernel().queue(self._source._env)
            f=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if not pending or f.engine_steps!=before.engine_steps+1:return f
            offer=physical_offer(self,f)
            if offer is None:return f
            self._single_memory=offer
            bits=tuple(110<=j<110+len(offer[2]) for j in range(len(f.supported_actions)))
            gaps=('remaining_grid_inventory_actions_unverified',) if any(f.state.vector[17:22]) else ()
            self._current=replace(f,page=single.PAGE,frame_id=str(uuid4()),policy_mask=None if gaps else bits,supported_actions=bits,action_gaps=gaps)
            return self._current
