"""Drink or discard observed bottled effects without closing the Secret draw-pile grid."""
from dataclasses import replace
from numbers import Integral
from experiments.policy_neow_cards.session import require
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from ...combat_edges.campaign_stops.skills import session as skill
from ...draw_attack import session as weapon
from ...selection_inventory import belt
from ...selection_inventory.remaining_belt import session as poison
from ...selection_inventory.queued_drinks import session as ancient
from ...shop_range.audit import POT,REL
GAP='combat_selection_inventory_unverified'
GRIDS={skill.GRID:('SECRET_TECHNIQUE',skill.probe),weapon.GRID:('SECRET_WEAPON',weapon.probe)}
KNOWN={'POISON_POTION','ANCIENT_POTION'}

def controls(e,f):
    if f.page not in GRIDS or f.done or f.engine_steps!=e._source._env.steps or f.state.vector[5:8]!=(20,9,1):return None
    if not getattr(e,'_r7_skill_grid',None):return None
    raw,piles,slots=e._r7_skill_grid;v=f.state.vector;task,reader=GRIDS[f.page]
    if (raw is not e._source._current or raw is not e._raw or raw.engine_steps!=f.engine_steps or
        raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or raw.choice_metadata['selection']['task_name']!=task or
        v[16:22]!=raw.raw_base[16:22] or not any(v[17:22])):return None
    held={i:POT.get(w) for i,w in enumerate(v[17:22]) if w}
    if (not KNOWN.intersection(held.values()) or any(REL.get(w)=='TOY_ORNITHOPTER' for w in v[32:112:2] if w)):
        return None
    if tuple(reader().grid(e._source._env,f.engine_steps))!=slots or skill.previous.cards(e)!=piles:return None
    rows=[v[993+52*i:1000+52*i] for i in range(5)]
    if any(row!=raw.raw_base[993+52*i:1000+52*i] for i,row in enumerate(rows)):return None
    alive=[i for i,row in enumerate(rows) if row[0]>0 and row[1]>0 and row[4:7]==(0,0,1)]
    known={i:k for i,k in held.items() if k in KNOWN}
    keys={105+i for i in known}
    keys.update(70+i for i,k in known.items() if k=='ANCIENT_POTION')
    keys.update(75+5*t+i for i,k in known.items() if k=='POISON_POTION' for t in alive)
    return keys, len(known)==len(held) and ('POISON_POTION' not in known.values() or bool(alive))

def install(e):
    prior=e.step
    def publish(f):
        info=controls(e,f)
        if not info:return f
        keys,full=info;mask=tuple(b or i in keys for i,b in enumerate(f.supported_actions))
        gaps=tuple(g for g in f.action_gaps if not(full and g==GAP))
        e._current=replace(f,supported_actions=mask,policy_mask=mask if full and not gaps else None,action_gaps=gaps)
        return e._current
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;spec=controls(e,f) if f else None
            if spec is None or not isinstance(a,Integral) or isinstance(a,bool) or a not in spec[0]:
                return publish(prior(a,frame_id=frame_id,action_version=action_version))
            if f.frame_id!=frame_id:raise StaleFrameError('Expired secret draw-pile grid')
            if f.action_version!=action_version:raise InterfaceMismatch('Secret picker action version changed')
            if not f.supported_actions[a]:raise UnverifiedSemanticsError('No such potion on this grid')
            raw,piles,slots=e._r7_skill_grid;env=e._source._env;task=int(raw.raw_base[26])
            target,slot=divmod(a-75,5) if 75<=a<105 else (None,a-(105 if a>=105 else 70))
            wire=int(raw.raw_base[17+slot]);eid=(75+slot) if a>=105 else 50+slot*5+(target or 0)
            if a>=105:belt.kernel().apply(env,f.engine_steps,task,slot,wire,False)
            elif POT[wire]=='ANCIENT_POTION':ancient.Kernel.apply(env,f.engine_steps,task,slot,wire,True)
            else:poison.Kernel.apply(env,f.engine_steps,task,slot,wire,True,target)
            if a<105:e._hand_potion_tags=True
            updated,after=e._refresh(raw,eid)
            expected=list(raw.raw_base);expected[17+slot]=0
            require(updated.raw_base==tuple(expected) and skill.previous.cards(e)==piles and
                    tuple(GRIDS[f.page][1]().grid(env,env.steps))==slots,'Potion changed a physical draw-pile choice')
            e._r7_skill_grid=(updated,piles,slots)
            base={110+j for j in range(len(slots))};mask=tuple(i in base for i in range(len(after.supported_actions)))
            values=list(after.state.vector);values[27:29]=[1,0]
            gaps=(GAP,) if any(values[17:22]) else ()
            e._current=replace(after,page=f.page,state=replace(after.state,vector=tuple(values)),supported_actions=mask,policy_mask=None if gaps else mask,action_gaps=gaps)
            return publish(e._current)
    e.step=advance
    return e
