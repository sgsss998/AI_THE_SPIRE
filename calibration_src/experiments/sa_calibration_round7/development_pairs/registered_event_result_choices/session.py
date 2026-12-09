"""Expose a completed first-act event after checking its random draw and all permanent changes."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...event_results import session as events
from ...event_leave import session as leave
from ...shop_range.followup.effects import Sequence,paint
from ...deep_events.wheel_relics.session import words,observer

GAP='observed_event_result_optional_bottle'
FISH='Big Fish';GOOP='World of Goop'
def ids(*names):return {events.relic_id(n) for n in names}
PASSIVE=ids('RING_OF_THE_SNAKE','NEOWS_LAMENT','TINY_HOUSE','COFFEE_DRIPPER','BAG_OF_MARBLES','EMPTY_CAGE','MATRYOSHKA')
COUNTERS={events.relic_id(n):count for n,count in [('CERAMIC_FISH',0),('MATRYOSHKA',3),('MOLTEN_EGG',0),('WAR_PAINT',0),('SUNDIAL',1)]}
PAINT=events.relic_id('WAR_PAINT')
GOOP_HELD=ids('ECTOPLASM','GINGER','CURSED_KEY','TUNGSTEN_ROD','POTION_BELT')
ITEMS={FISH:2,GOOP:0}

def randoms(e):
    live=observer().audit(e._source._env)
    return (live['steps'],words(live['all_rng'][11]),words(live['all_rng'][6]),tuple(tuple(live[n]) for n in ('common','uncommon','rare')))

def settle(name,slot,v,w,before,after):
    if slot!=ITEMS.get(name) or not before or not after or before[0]+1!=after[0]:return None
    old=events.relics(v);held=set(dict(old))
    if name==GOOP:
        if (held-GOOP_HELD or before[1:]!=after[1:] or v[2970:2979]!=(5,11,0,75,0,0,0,0,0)):return None
        loss=11-int(events.relic_id('TUNGSTEN_ROD') in held)
        gain=0 if events.relic_id('ECTOPLASM') in held else 75
        if v[0]<=loss:return None
        expected=(v[0]-loss,v[1],v[2]+gain)
        return bind(events.event_result,SLOTS={GOOP:(0,)},quoted_result=lambda n,x:expected)(name,slot,v,w,0)
    if held-PASSIVE:return None
    stream=Sequence(before[1]);roll=stream.integer(100);tier=0 if roll<50 else 1 if roll<83 else 2
    pools=before[3]
    if not pools[tier] or stream.state()!=after[1] or tuple(z[1:] if j==tier else z for j,z in enumerate(pools))!=after[3]:return None
    item=pools[tier][0]
    if item not in COUNTERS or item in held or events.relics(w)!=old+((item,COUNTERS[item]),):return None
    deck,next_rng=paint(v,before[2]) if item==PAINT else (events.deck(v),before[2])
    if next_rng!=after[2] or events.deck(w)!=deck+((events.REGRET,0),):return None
    if w[:3]!=(v[0],v[1],v[2]+9*int(item==events.CERAMIC)):return None
    return bind(events.event_result,box=lambda x,y:x is v and y is w)(name,slot,v,w,0)

def install(e):
    if getattr(e,'_event_pick_results',False):return e
    e._event_pick_results=True;owner=e._inner.delegate
    old_step=e.step;previous=owner._capture;pending=None
    def step(action,*,frame_id,action_version):
        nonlocal pending
        with e._lock:
            frame=e._current
            if frame is not None and frame.frame_id==frame_id and frame.page=='DELEGATED' and not frame.done:
                v=frame.state.vector
                if v[4:9]==(1,20,1,0,3) and any(v[9]==events.IDS[n]+1 and action==110+k for n,k in ITEMS.items()):
                    raw=e._raw;slot=action-110;origin=raw.choice_metadata['selection']['reviewed_public_event'];choices=[z for z in raw.choice_metadata['choices'] if z['kind_name']=='EVENT_OPTION']
                    if (raw is e._source._current and raw.packet_sha256==raw.choice_metadata['packet_sha256'] and
                        raw.engine_steps==frame.engine_steps==e._source._env.steps and origin['phase']==0 and origin['event_id']+1==v[9] and
                        tuple(origin['choice_slots'])==tuple(range(len(choices))) and len(choices)==(3 if slot==2 else 2) and
                        choices[slot]['kind_name']=='EVENT_OPTION' and choices[slot]['legal'] and choices[slot]['sim_action']==81+slot and
                        raw.backend_mask[81+slot] and e._source._env.is_valid(81+slot)):
                        pending=(raw,randoms(e))
            try:return old_step(action,frame_id=frame_id,action_version=action_version)
            finally:pending=None
    def capture(packet):
        transition=owner._transition;f=previous(packet)
        if pending is None or f.done or f.page!='EVENT_RESULT_UNVERIFIED' or f.action_gaps!=('event_outcome_page_unverified',) or not owner._event_pending or not transition:return f
        prior,aid,offer=transition;start,streams=pending
        if (offer is None or aid!=81+offer.physical or offer.name not in ITEMS or start.engine_steps!=prior.engine_steps or
            packet is not owner._delegate._current or packet.frame_id!=owner._source_id or f.engine_steps!=packet.engine_steps or f.engine_steps!=prior.engine_steps+1):return f
        if offer.name==FISH and not getattr(owner._delegate._session,'ordered_fish_bound',False):return f
        vec=settle(offer.name,offer.physical,offer.vector,packet.state.vector,streams,randoms(e))
        if vec is None:return f
        owner._current=replace(f,state=replace(f.state,vector=vec),page='EVENT_RESULT',supported_actions=events.LEAVE,policy_mask=None,action_gaps=(GAP,))
        return owner._current
    owner._capture=capture;e.step=step
    return bind(leave.install,GAPS={GAP,'event_result_full_mask_unverified'},FAMILIES={events.IDS[n]+1 for n in ITEMS})(e)
project=bind(leave.project,GAPS=leave.GAPS|{GAP})
