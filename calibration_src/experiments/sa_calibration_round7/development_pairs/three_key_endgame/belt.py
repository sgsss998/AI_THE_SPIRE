"""Keep the genuine combat choices beside a fallen Cultist while holding a Dexterity Potion."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ...deep_state.historical_routes.current.awakened import session as awake
from ...event_results.session import relics,relic_id
from ...shop_range.audit import POT
from ...selection_inventory.queued_drinks import session as picker
from silent_env.observation import schema
TAG='+cultist-dexterity-fairy-belt-v1'
DEX=next(i for i,n in POT.items() if n=='DEXTERITY_POTION')
FAIRY=next(i for i,n in POT.items() if n=='FAIRY_POTION')
TOY=relic_id('TOY_ORNITHOPTER');BARK=relic_id('SACRED_BARK')
DEX_AT=898+next(i for i,x in enumerate(next(b['fields'] for b in schema()['base_blocks'] if b['name']=='player')) if x['name']=='status_dexterity')

def certified_belt(f,raw,env):
    v=f.state.vector
    if v[16]!=2 or v[16:22]!=raw.raw_base[16:22] or {r for r,_ in relics(v)} & {TOY,BARK}:return False
    bottles={i:int(w) for i,w in enumerate(v[17:22]) if w}
    if DEX not in bottles.values() or any(w not in (DEX,FAIRY) for w in bottles.values()) or len(set(bottles.values()))!=len(bottles):return False
    expected={105+j:(75+j,False,j) for j in bottles}
    for j,wire in bottles.items():
        if wire==DEX:expected[70+j]=(50+j*5,True,j)
    if {a for a in range(60,110) if f.supported_actions[a]}!=set(expected):return False
    before=raw.raw_base
    for code,drink,j in expected.values():
        if not env.is_valid(code):return False
        copy=env.clone()
        if not copy.step(code):return False
        ended=tuple(copy.observe());wanted=list(before);wanted[17+j]=0
        if drink:wanted[DEX_AT]+=2
        if tuple(wanted)!=ended:return False
    return True

def certified_discard(f,raw,env):
    v=f.state.vector
    if v[16]!=2 or v[16:22]!=raw.raw_base[16:22] or {r for r,_ in relics(v)} & {TOY,BARK}:return False
    bottles=[int(w) for w in v[17:22] if w]
    if not set(bottles)<={DEX,FAIRY} or len(bottles)!=len(set(bottles)):return False
    pending=[x for x in picker.Kernel.queue(env) if x]
    if pending not in ([],[DEX*6]) or DEX not in bottles and pending!=[DEX*6]:return False
    sel=raw.choice_metadata['selection'];order=raw.hand_order
    if (not order.active or sel['input_state']!=2 or sel['task_name'] not in ('DISCARD','RETAIN') or sel['pick_count'] not in (1,2) or
            (sel['task_name']=='RETAIN' and sel['pick_count']!=1) or
            bool(sel['can_pick_zero'])!=(sel['task_name']=='RETAIN') or sel['can_pick_any_number'] or len(order.selected)>sel['pick_count'] or
            not 1<=len(order.all)<=10 or len(order.all)!=len(set(order.all)) or
            tuple(sel['selected_original_slots_in_order'])!=order.selected):return False
    rights=picker.menu(f,raw) if bottles else (set(),set(),True)
    if not rights or not rights[2]:return False
    drops,drinks,_=rights
    items={a.policy_id for a in raw.bindings}
    shown={i for i,x in enumerate(f.supported_actions) if x}
    if items & (drops|drinks) or shown!=items|drops|drinks:return False
    physical=tuple(i in items for i in range(len(f.supported_actions)))
    return awake.fight.checked_bindings(replace(f,supported_actions=physical),raw,env,set(),True)

def attach(owner):
    node=owner
    while not isinstance(node,awake.fight.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','_owner','owner') if k in vars(node)),None)
        if node is None:raise ValueError('Missing combat decision owner')
    pages=node.pages;previous=pages._publish
    if pages._source is not None:raise ValueError('Install before the first combat decision')
    def publish(f):
        before=pages._source;out=previous(f);v=f.state.vector
        if (before is None or f.done or f.page!='DELEGATED' or v[4:9]!=(3,20,9,1,7) or
                before.state.vector[3:10]!=v[3:10] or f.action_gaps or f.policy_mask!=f.supported_actions or
                out.action_gaps!=('death_boundary_unknown',) or any(out.supported_actions)):return out
        e=pages._backing;raw=e._raw;env=e._source._env
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
        w=awake.fight.r3.ordinary.observer().inspect(env)
        if (tuple(m['id'] for m in w['rows'])!=awake.NAMES or not w['rows'][2]['targetable']):return out
        pair=awake.CHECK(f,w)
        if not pair or pair[1]:return out
        if w['input']==2 and 1<=w['queue']<=4:
            if not certified_discard(f,raw,env):return out
        elif w['input']!=1 or w['queue'] or not certified_belt(f,raw,env):return out
        elif not awake.fight.checked_bindings(f,raw,env,set(pair[0]),False):return out
        values=list(out.state.vector)
        for j in pair[0]:
            off=993+52*j
            if before.state.vector[off:off+3]==v[off:off+3]:values[off+10:off+52]=[0]*42
        pages.phase=awake.fight.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=f.supported_actions,
                               policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner

def wrap(parent):
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(e=None):
        e=parent.make_engine() if e is None else e
        return Public(attach(parent.make_session(e)),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,('development_pairs/three_key_endgame/belt.py',))
    return SimpleNamespace(__name__=parent.__name__+'.awakened_dex_belt',make_engine=parent.make_engine,make_session=make_session,
            interface_signature=signature,checks=parent.checks)
