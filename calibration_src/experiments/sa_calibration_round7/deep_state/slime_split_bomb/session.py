"""Slime Boss splitting uses die(false), suppressing a planted Corpse Explosion."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ...combat_edges.last_stops.poison_split import session as native

BOMB=native.ordinary.STATUS['CORPSE_EXPLOSION']

def attach(owner):
    layer=owner
    while not isinstance(layer,native.ordinary.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_r7_bomb_split',False):raise InterfaceMismatch('Install before reset')
    previous=pages._publish
    def publish(f):
        before=pages._source;result=previous(f);aid=getattr(pages,'_last_action',None)
        if not before or aid!=170 or getattr(pages,'_split_boss_row',None) or f.done:return result
        started=before.state.vector
        if started[993]!=native.base.PARENT or started[993+BOMB]<=0:return result
        v=list(started);v[993+BOMB]=0
        proof=native.receipt(replace(before,state=replace(before.state,vector=tuple(v))),f,aid)
        if not proof:return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=f.state.vector[993:1253]:return result
        w=native.ordinary.r3.ordinary.observer().inspect(e._source._env);actors=w['rows']
        hp=started[994]-started[993+native.POISON]
        if (w['steps']!=f.engine_steps or w['physical_order']!=[0,-1,2] or w['alive']!=2 or not w['in_battle']
                or w['over'] or not w['undecided'] or w['input']!=1 or any(w[k] for k in (
                    'card_queue','queue','end_queued','turn_ended','has_horn','has_specimen'))):return result
        if ([m['id'] for m in actors]!=['SPIKE_SLIME_L','INVALID = 0','ACID_SLIME_L'] or
                [(m['hp'],m['max'],m['targetable']) for m in actors]!=[(hp,hp,True),(0,0,False),(hp,hp,True)] or
                any(m['powers'] or m['block'] or m['half_dead'] or m['escaping'] or m['will_escape'] for m in actors)):return result
        if f.policy_mask!=f.supported_actions or f.action_gaps or not native.ordinary.checked_bindings(f,raw,e._source._env,{1},False):return result
        v=list(result.state.vector);v[1045:1097]=proof[1];pages._split_boss_row=proof;pages.phase=native.ordinary.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(v)),supported_actions=f.supported_actions,
                               policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._r7_bomb_split=True
    return owner
