"""Allow a proven physical potion without changing a pending Nightmare or Forethought hand choice."""
from dataclasses import replace
from numbers import Integral
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ...combat_edges.last_stops.choices import session as choices
from ...event_results.session import relic_id,relics
from ...selection_inventory import belt
from ...selection_inventory.queued_drinks import session as powers
from ...selection_inventory.remaining_belt import session as targeted
from ...shop_range.audit import POT

PARTIES={'NIGHTMARE':('FLEX_POTION',relic_id('ASTROLABE')),'FORETHOUGHT':('POISON_POTION',relic_id('RING_OF_THE_SNAKE'))}
GAP='combat_selection_inventory_unverified'
LOUSE_ROWS=[choices.ENUM['MonsterId'][m]+1 for m in ('RED_LOUSE','GREEN_LOUSE')]+[0]*3

def controls(e,f):
    if f is None or f.page!=choices.HAND_PAGE or f.done:return None
    m=e._remaining_menu;raw=e._raw
    if (m is None or m.task not in PARTIES or m.layout is None or raw is not m.raw or raw is not e._source._current
            or raw.engine_steps!=f.engine_steps or not f.state.vector[7] or raw.raw_base[17:22]!=f.state.vector[17:22]
            or m.objects!=choices.cards(e) or m.raw.choice_metadata['selection']['task_name']!=m.task):return None
    name,relic=PARTIES[m.task];v=f.state.vector
    if (set(relics(v))!={(relic,0)} or v[16]!=2 or sum(bool(w) for w in v[17:22])!=1
            or v[17]==0 or POT.get(v[17])!=name or f.state.vector[993:1253]!=raw.raw_base[993:1253]):return None
    if m.task=='NIGHTMARE':return {70:(0,None),105:(0,None)}
    entities=[tuple(v[993+52*i:1000+52*i]) for i in range(5)]
    if [z[0] for z in entities] != LOUSE_ROWS:return None
    mapping={105:(0,None)}
    for j,r in enumerate(entities[:2]):
        if r[1]>0 and r[4:7]==(0,0,1):mapping[75+5*j]=(0,j)
    return mapping if len(mapping)>1 else None


def install(e):
    if getattr(e,'_physical_single_hand_belt',False) or e._current is not None:raise InterfaceMismatch('Install the hand-belt adapter once before reset')
    e._physical_single_hand_belt=True;prior=e.step
    def show(frame):
        rights=controls(e,frame)
        if rights is None or set(frame.action_gaps)-{GAP}:return frame
        mask=tuple(b or i in rights for i,b in enumerate(frame.supported_actions))
        e._current=replace(frame,supported_actions=mask,policy_mask=mask,action_gaps=())
        return e._current
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;options=controls(e,f)
            if isinstance(a,bool) or not isinstance(a,Integral) or options is None or a not in options:
                return show(prior(a,frame_id=frame_id,action_version=action_version))
            if f.frame_id!=frame_id:raise StaleFrameError('The selected hand or bottle changed')
            if f.action_version!=action_version:raise InterfaceMismatch('Unexpected single-hand potion version')
            m=e._remaining_menu;raw=e._raw;env=e._source._env;slot,target=options[a]
            wire=int(raw.raw_base[17+slot]);task=int(raw.raw_base[26])
            if a==105:belt.kernel().apply(env,f.engine_steps,task,slot,wire,False)
            elif m.task=='NIGHTMARE':powers.Kernel.apply(env,f.engine_steps,task,slot,wire,True)
            else:targeted.Kernel.apply(env,f.engine_steps,task,slot,wire,True,target)
            if a!=105:e._hand_potion_tags=True
            eid=75+slot if a==105 else 50+5*slot+(target or 0)
            updated,after=e._refresh(raw,eid);wanted=list(raw.raw_base);wanted[17+slot]=0
            if updated.raw_base!=tuple(wanted) or updated.engine_steps!=raw.engine_steps+1 or choices.cards(e)!=m.objects:
                raise InterfaceMismatch('Before confirmation a bottle changed an entity or a card')
            m.raw=updated;m.base=after;e._remaining_menu=m
            return show(e._remaining_choice_frame(m))
    e.step=advance
    return e
