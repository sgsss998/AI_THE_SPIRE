"""A power potion can be drunk while a colorless potion's three cards are still displayed."""
from dataclasses import dataclass,replace
from numbers import Integral
from experiments.policy_neow_cards.session import require
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.observation import schema
from ..combat_edges.residual.session import potion_offer
from ..grids.colorless import COLORLESS
from ..selection_inventory import belt
from ..selection_inventory.card_potions import session as effects
from ..shop_range.audit import POT,REL
GAP='combat_offer_inventory_actions_unverified'
@dataclass
class Offer:
    raw: object
    kind: str
    stage: str
    slots: tuple
    faces: tuple
    enemies: tuple
    rng: tuple
    verified: bool=False
    shown_corpses: tuple=()
def available(e,f,kind):
    raw=e._raw
    if (f.done or f.page!='DELEGATED' or raw is None or raw is not e._source._current or raw.engine_steps!=f.engine_steps or
        f.state.vector[5:8]!=(20,9,1) or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return None
    cfg=raw.choice_metadata['selection'];rows=raw.choice_metadata['choices'];n=3 if kind=='COLORLESS' else 4;v=f.state.vector
    if cfg['task_name']!='DISCOVERY' or not cfg['combat_select_active'] or cfg['multi_task'] or cfg['input_state']!=2 or len(rows)!=n:return None
    tokens=[(110+i,81+i,'select_offered_card') for i in range(3)]+([(177,84,'skip_offers')] if n==4 else [])
    if [(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings]!=tokens or [i for i,on in enumerate(raw.backend_mask) if on]!=list(range(81,81+n)):return None
    faces=[]
    for i,r in enumerate(rows):
        code=r['sim_action'];ref=r['source_ref'];off=322+i*6
        if (not r['described'] or not r['legal'] or not e._source._env.is_valid(code) or ref['public_slot']!=i or
            ref['base_offset']!=off or v[off+5]!=1 or r['parameters']!=v[off+1:off+5]):return None
        if i==3:
            if ref['container']!='displayed_skip' or r['kind_name']!='SKIP':return None
            continue
        c=r['card_identity'];uid=c['native_id'];wire=int(v[off+1])
        if (ref['container']!='displayed_card_offers' or r['kind_name']!='CARD' or c['observation_id']!=wire or
            e._source._backend.CARD_IDS[wire-1]!=uid or (uid not in COLORLESS if kind=='COLORLESS' else schema()['native_card_types'][str(wire-1)]!='POWER')):return None
        faces.append(uid)
    return tuple(faces) if len(set(faces))==3 else None

def active(e,f):
    m=getattr(e,'_nested_offer',None)
    return m if m and m.raw is e._raw and f is not None and m.faces==available(e,f,m.kind) else None

def project(f,e):
    m=active(e,f)
    if not m or not m.verified:return f
    ids={110,111,112}|({177} if m.kind=='POWER' else set());slots=m.slots if m.stage=='available' else ()
    for j in slots:ids.update((70+j,105+j))
    mask=tuple(i in ids for i in range(len(f.supported_actions)))
    values=list(f.state.vector)
    if m.stage=='available':
        m.shown_corpses=tuple((i,tuple(values[i:i+52])) for i in range(993,1253,52)
                              if values[i] and not values[i+1] and values[i+4] and not values[i+6])
    else:
        for i,row in m.shown_corpses:
            require(tuple(values[i:i+7])==row[:7],'A corpse changed identity or regained targetability')
            values[i:i+52]=row
    return replace(f,state=replace(f.state,vector=tuple(values)),supported_actions=mask,policy_mask=mask,action_gaps=())

def install(e):
    prior=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;m=active(e,f);raw=e._raw;env=e._source._env
            proxy=getattr(e,'_nested_input',None)
            if proxy:
                require(m and m.verified and tuple(effects.extension().rng(env))==m.rng and proxy[0] is raw and a==110 and f.frame_id==frame_id and action_version==f.action_version,'Expired physical card-offer source')
                requested=proxy[1];drink=70<=requested<75;slot=requested-(70 if drink else 105)
                require(m.stage=='available' and slot in m.slots and POT.get(raw.raw_base[17+slot])=='POWER_POTION','Wrong potion on card offer')
                wire=int(raw.raw_base[17+slot]);old_cards=effects.extension().cards(env);prior_rng=effects.extension().rng(env)
                if drink:effects.Kernel.apply(env,raw.engine_steps,int(raw.raw_base[26]),slot,wire,True);e._hand_potion_tags=True
                else:belt.kernel().apply(env,raw.engine_steps,int(raw.raw_base[26]),slot,wire,False)
                eid=(50+5*slot) if drink else (75+slot);new,post=e._refresh(raw,eid)
                want=list(raw.raw_base);want[17+slot]=0
                require(new.raw_base==tuple(want) and effects.extension().cards(env)==old_cards and effects.extension().rng(env)==prior_rng and
                        available(e,post,m.kind)==m.faces,'Potion consumed a card choice, physical card, or RNG before card selection')
                e._nested_offer=Offer(new,m.kind,'queued' if drink else 'discarded',(),m.faces,m.enemies,m.rng,True,m.shown_corpses)
                return post
            before=f;out=prior(a,frame_id=frame_id,action_version=action_version)
            if m:
                if not (110<=a<=112 or a==177):return out
                e._nested_offer=None
                if m.stage=='queued':
                    fresh=available(e,out,'POWER')
                    require(fresh and e._raw.raw_base[993:1253]==m.enemies,'Second potion did not yield an independent power-card offer')
                    e._nested_offer=Offer(e._raw,'POWER','second',(),fresh,m.enemies,tuple(effects.extension().rng(env)),True,m.shown_corpses)
                return out
            if (before is None or a not in (70,71) or POT.get(before.state.vector[17+a-70])!='COLORLESS_POTION' or
                not potion_offer(before,a,out,e._raw,e._source._backend)):return out
            v=out.state.vector;held=[REL.get(n) for n in v[32:112:2] if n]
            slots=tuple(i for i,w in enumerate(v[17:22]) if w)
            if (held!=['RING_OF_THE_SNAKE'] or len(slots)!=1 or POT.get(v[17+slots[0]])!='POWER_POTION' or
                len(effects.extension().cards(env)[0])>=9):return out
            faces=available(e,out,'COLORLESS')
            if faces:e._nested_offer=Offer(e._raw,'COLORLESS','available',slots,faces,e._raw.raw_base[993:1253],tuple(effects.extension().rng(env)))
            return out
    e.step=advance
    return e

def attach(owner,e):
    from ..death_family import session as family
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner','_owner') if k in vars(layer)),None)
        require(layer is not None,'Missing physical combat settlement layer')
    pages=layer.pages;previous=pages._publish
    def publish(f):
        result=previous(f);m=active(e,f)
        if not m:return result
        if m.stage=='available' and not m.verified:
            if ({i for i,on in enumerate(result.supported_actions) if on}!={110,111,112} or
                not set(result.action_gaps)<={GAP}):return result
            m.verified=True
        if m.stage=='second':m.verified=True
        require(e._raw.raw_base[993:1253]==m.enemies and e._source._env.steps==f.engine_steps,'Enemy rows changed during pure offer')
        pages.phase=family.r3.phase.CLEAR
        # Parent dispatch must be able to receive the already checked physical card rows.
        # Extra potion inputs are projected only after all inherited card/monster checks.
        cards={110,111,112}|({177} if m.kind=='POWER' else set());mask=tuple(i in cards for i in range(len(f.supported_actions)))
        gaps=(GAP,) if m.stage=='available' else ()
        pages._current=replace(result,supported_actions=mask,policy_mask=mask if not gaps else None,action_gaps=gaps)
        return pages._current
    pages._publish=publish
    return owner
