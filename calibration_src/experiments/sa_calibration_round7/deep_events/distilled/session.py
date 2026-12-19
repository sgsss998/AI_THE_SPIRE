"""Resolve the original Discovery opened between Distilled Chaos autoplay cards."""
from dataclasses import replace
from ...death_family import session as family
from ...combat_edges.last_stops.choices.session import cards
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL

IDS=family.schema()['enums']['CardId']
BANE=IDS['ASCENDERS_BANE']+1
DISCOVERY=IDS['DISCOVERY']+1
STRIKE=IDS['STRIKE_GREEN']+1

def rights(mask):
    return {i for i,v in enumerate(mask) if v}
def matches_start(f):
    if f is None or f.done or f.page!='DELEGATED':return False
    v=f.state.vector
    return (v[5:8]==(20,9,1) and v[903]==0 and [REL.get(w) for w in v[32:112:2] if w]==['RING_OF_THE_SNAKE']
            and [POT.get(w) for w in v[17:22] if w]==['DISTILLED_CHAOS'] and
            all((v[993+52*i+1]==0)==bool(v[993+52*i+4]) for i in range(2)) and
            v[993] and v[1045] and not v[1097] and not f.action_gaps)

def checked_menu(e,before,previous_cards,f,action):
    raw=e._raw;env=e._source._env;v=f.state.vector;a=before.state.vector
    if (not isinstance(action,int) or not 70<=action<75 or not before.supported_actions[action]
        or POT.get(a[17+action-70])!='DISTILLED_CHAOS' or any(v[17:22]) or f.page!='DELEGATED' or f.done
        or a[:17]!=v[:17] or a[898:903]!=v[898:903] or raw is not e._source._current or raw.engine_steps!=f.engine_steps
        or before.engine_steps+1!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return None
    old_hand,old_discard,old_draw=previous_cards[:3]
    if old_hand or len(old_draw)!=2 or [x[0] for x in old_draw]!=[DISCOVERY,BANE] or any(x[2] for x in old_draw):return None
    sel=raw.choice_metadata['selection'];rows=raw.choice_metadata['choices']
    if (sel['task_name']!='DISCOVERY' or sel['input_state']!=2 or sel['pick_count']!=1 or
        not sel['combat_select_active'] or sel['multi_task'] or sel['can_pick_zero'] or sel['can_pick_any_number'] or len(rows)!=3
        or not rights(raw.backend_mask)=={81,82,83} or [(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings]
        !=[(110+i,81+i,'select_offered_card') for i in range(3)]):return None
    offered=[]
    for i,row in enumerate(rows):
        ref=row['source_ref'];off=322+6*i;face=row['card_identity']
        if (row['kind_name']!='CARD' or not row['legal'] or not row['described'] or ref['public_slot']!=i
            or ref['container']!='displayed_card_offers' or ref['base_offset']!=off or row['sim_action']!=81+i
            or not env.is_valid(81+i) or v[off:off+6]!=(1,*row['parameters'],1)
            or face['observation_id']!=v[off+1] or face['native_id']!=e._source._backend.CARD_IDS[int(v[off+1])-1]):return None
        offered.append(face['observation_id'])
    witness=family.r3.ordinary.observer().inspect(env);actors=witness['rows']
    if (len(set(offered))!=3 or witness['input']!=2 or witness['queue']!=1 or witness['card_queue']!=1 or
        witness['physical_order']!=[0,1] or witness['alive']!=1 or witness['turn_ended'] or witness['has_horn'] or
        witness['has_specimen'] or witness['over'] or witness['end_queued'] or not witness['undecided'] or
        [r['id'] for r in actors]!=['SPIKE_SLIME_S','ACID_SLIME_M'] or actors[0]['hp'] or actors[0]['targetable']
        or not actors[1]['targetable'] or actors[1]['hp']<=6 or actors[1]['block'] or actors[1]['powers']
        or a[993:1003]!=v[993:1003] or a[1045:1097]!=v[1045:1097]):return None
    queued=belt.kernel().autoplay(env)
    if len(queued)!=1:return None
    pos,card,uid,upgrade,cost,turn_cost,xflags,target,energy,flags,regret=queued[0]
    if (pos,card,upgrade,cost,turn_cost,xflags,target,energy,flags,regret)!=(0,STRIKE,0,1,1,0,2,0,10,0):return None
    hand,discard,draw=cards(e)[:3]
    if hand or discard!=(old_draw[1],) or {r[1] for r in draw}|{uid-1}!={r[1] for r in old_discard} or len(draw)+1!=len(old_discard):return None
    return tuple(offered)

def attach(owner,e):
    node=owner
    while not isinstance(node,family.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:raise ValueError('Missing combat settlement session')
    pages=node.pages;old=pages._publish;source=None
    def publish(f):
        nonlocal source
        last=source;prior=pages._source;result=old(f);source=None
        if last and prior is last[0] and result.action_gaps==('death_boundary_unknown',):
            faces=checked_menu(e,last[1],last[2],f,getattr(pages,'_last_action',None))
            if faces:
                v=list(result.state.vector);v[993:1045]=last[1].state.vector[993:1045]
                mask=tuple(i in (110,111,112) for i in range(len(result.supported_actions)))
                pages.phase=family.r3.phase.CLEAR
                result=pages._current=replace(result,state=replace(result.state,vector=tuple(v)),supported_actions=mask,policy_mask=mask,action_gaps=())
        if matches_start(result):source=(f,result,cards(e))
        return result
    pages._publish=publish
    return owner
