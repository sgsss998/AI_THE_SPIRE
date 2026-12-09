"""Compact retired gremlins only at stable decisions in the Gremlin Leader encounter."""
from dataclasses import replace
from threading import RLock
from ...death_family import session as family
from ...deep_state.gremlin_leader import session as leader
from ..gremlin_second_summon.session import coordinate,EXTENSION,Session as Prior
from silent_env.interface import InterfaceMismatch
TAG='+gremlin-occupied-targets-v1'

def occupied(w):
    indices=w['physical_order'];actors=w['rows']
    if len(indices)<9 or len(actors)!=4 or any(i not in (-1,0,1,2,3) for i in indices):return None
    order=tuple(i for i in indices if i>=0)
    if order!=(0,1,2,3) or actors[3]['id']!='GREMLIN_LEADER':return None
    if any(m['id'] not in leader.GREMLINS for m in actors[:3]):return None
    if any(m['half_dead'] or m['escaping'] or m['will_escape'] for m in actors):return None
    return order

def stable(w):
    return (w['in_battle'] and w['undecided'] and not w['over'] and not any(
        w[k] for k in ('card_queue','end_queued','turn_ended','has_horn','has_specimen')))

class Session(Prior):
    def __init__(self,owner,engine):
        self.delegate=owner;self.engine=engine;self._lock=RLock();self.current=self.original=None;self.reverse={}
        self.order=();self.valid=False
        chain=[];layer=owner
        while layer is not None:
            chain.append(layer)
            layer=next((vars(layer)[k] for k in ('delegate','owner','base') if k in vars(layer)),None)
        original=next(x for x in chain if isinstance(x,leader.Session))
        self.pages=next(x.pages for x in chain if isinstance(x,family.r3.TransitionSession))
        if self.pages._source is not None:raise InterfaceMismatch('Attach before the initial combat decision')
        low=self.pages._publish;outer=original._publish
        def capture(f):
            self.order=();self.valid=False
            result=low(f);raw=engine._source._current
            if f.done or raw is None or raw is not engine._raw or raw.engine_steps!=f.engine_steps or not leader.encounter(f.state.vector):return result
            w=family.r3.ordinary.observer().inspect(engine._source._env);order=occupied(w)
            if not order or w['steps']!=f.engine_steps or not stable(w) or raw.state.vector[993:1253]!=f.state.vector[993:1253]:return result
            rows=family.r3.ordinary.rows(f.state.vector)
            for m,row in zip(w['rows'],rows[:4],strict=True):
                if ((family.MONSTERS[m['id']]+1,m['hp'],m['max'],m['block'])!=row[:4] or m['targetable']!=bool(row[6])):return result
            if f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions:return result
            hand=w['input']==2 and raw.hand_order.active
            if not hand and not(w['input']==1 and not w['queue']):return result
            dead={i for i,m in enumerate(w['rows']) if not m['targetable']}
            if not family.checked_bindings(f,raw,engine._source._env,dead,hand):return result
            self.order=order;self.valid=True;self.pages.phase=family.r3.phase.CLEAR
            gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
            self.pages._current=replace(result,supported_actions=f.supported_actions,policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
            return self.pages._current
        def retain_storage(f):
            out=outer(f)
            if self.valid:
                original._bindings={a:a for a,ok in enumerate(f.supported_actions) if ok};original._public=f
                return f
            return out
        self.pages._publish=capture;original._publish=retain_storage
    def project(self,f):
        self.original=f;v=list(f.state.vector);edges={a:a for a,on in enumerate(f.supported_actions) if on}
        if self.valid and not f.done and leader.encounter(v):
            if any(v[EXTENSION:EXTENSION+106]):raise InterfaceMismatch('Unused original rows are occupied')
            rows=family.r3.ordinary.rows(v);order=self.order
            v[993:1253]=[x for i in order for x in rows[i]]+[0]*52
            v[3168:3173]=[v[3168+i] for i in order]+[0];v[1770]=len(order)
            edges={coordinate(a,order):a for a in edges}
            if len(edges)!=sum(f.supported_actions):raise InterfaceMismatch('Duplicate projected target')
        mask=tuple(i in edges for i in range(len(f.supported_actions)));self.reverse=edges
        self.current=replace(f,state=replace(f.state,vector=tuple(v),state_version=f.state.state_version+TAG),
                             supported_actions=mask,policy_mask=mask if f.policy_mask is not None else None)
        return self.current
    def reset(self,*a,**kw):
        with self._lock:return self.project(self.delegate.reset(*a,**kw))
    def reset_fixture(self,*a,**kw):
        with self._lock:return self.project(self.delegate.reset_fixture(*a,**kw))
