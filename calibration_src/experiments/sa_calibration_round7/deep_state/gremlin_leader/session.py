"""Expose the real target list, skipping reserved spawning positions in a Gremlin Leader battle."""
from dataclasses import replace
from numbers import Integral
from threading import RLock
from ...death_family import session as family
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch

LEADER=family.MONSTERS['GREMLIN_LEADER']+1
GREMLINS={'SNEAKY_GREMLIN','FAT_GREMLIN','MAD_GREMLIN','SHIELD_GREMLIN','GREMLIN_WIZARD'}
def encounter(v):
    return v[4:9]==(2,20,9,1,4) and v[1149]==LEADER
def inspect(e,f):
    v=f.state.vector
    if not encounter(v):return None
    raw=e._source._current
    if raw is None or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return None
    w=family.r3.ordinary.observer().inspect(e._source._env)
    order=w['physical_order'];actors=w['rows'];rows=family.r3.ordinary.rows(v)
    if (w['steps']!=f.engine_steps or len(actors)!=4 or actors[3]['id']!='GREMLIN_LEADER'
        or not 1<=len(order)<=5 or len(set(order))!=len(order) or not set(order)<=set(range(4)) or 3 not in order):
        return None
    for i,(actor,row) in enumerate(zip(actors,rows)):
        if i not in order:
            if actor['id']!='INVALID = 0' or actor['targetable'] or actor['max'] or actor['hp']:return None
            continue
        if (i<3 and actor['id'] not in GREMLINS or actor['half_dead'] or actor['escaping'] or actor['will_escape']
                or (family.MONSTERS[actor['id']]+1,actor['hp'],actor['max'],actor['block'])!=row[:4]
                or bool(row[6])!=actor['targetable']):return None
    return w
def raw_actions(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        attrs=vars(layer);layer=next((attrs[k] for k in ('delegate','owner','base') if k in attrs),None)
        if layer is None:raise InterfaceMismatch('Gremlin decision owner missing')
    pages=layer.pages;previous=pages._publish
    if layer._frame is not None or getattr(pages,'_r7_gremlin_order',False):raise InterfaceMismatch('Install before reset')
    def publish(frame):
        result=previous(frame);v=frame.state.vector
        if frame.done or not encounter(v) or frame.page!='DELEGATED' or frame.action_gaps:return result
        e=pages._backing;raw=e._source._current
        evidence=inspect(e,frame)
        if evidence is None or frame.policy_mask!=frame.supported_actions or raw is not e._raw:return result
        w=evidence
        if not w['in_battle'] or not w['undecided'] or w['over'] or any(w[k] for k in ('card_queue','end_queued','turn_ended')):return result
        hand=w['input']==2 and raw.hand_order.active
        if not hand and not (w['input']==1 and not w['queue']):return result
        blocked={i for i,m in enumerate(w['rows']) if not m['targetable']}
        if not family.checked_bindings(frame,raw,e._source._env,blocked,hand):return result
        pages.phase=family.r3.phase.CLEAR
        gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        result=replace(result,supported_actions=frame.supported_actions,policy_mask=None if gaps else frame.policy_mask,action_gaps=gaps)
        pages._current=result
        return result
    pages._publish=publish;pages._r7_gremlin_order=True
    return owner
def target_id(action,order):
    if 10<=action<60:slot=(action//10)-1;stride=10;base=10
    elif 75<=action<100:slot=(action-75)//5;stride=5;base=75
    else:return action
    return base+order.index(slot)*stride+(action-base)%stride if slot in order else None

class Session:
    def __init__(self,owner,e):
        self.delegate=raw_actions(owner);self.engine=e;self._lock=RLock();self._public=None;self._bindings={}
    def __getattr__(self,key):return getattr(self.delegate,key)
    def from_storage(self,policy):
        return next((a for a,b in self._bindings.items() if b==policy),None)
    def _publish(self,f):
        self._bindings={i:i for i,b in enumerate(f.supported_actions) if b}
        if encounter(f.state.vector):
            w=inspect(self.engine,f)
            if w is None and not f.done:
                self._bindings={};none=(False,)*len(f.supported_actions)
                f=replace(f,supported_actions=none,policy_mask=None,action_gaps=('gremlin_replaced_or_overflowed_rows',))
            if w is not None:
                order=w['physical_order'];v=list(f.state.vector);rows=family.r3.ordinary.rows(v)
                actual=[rows[i] for i in order];actual.extend([(0,)*52]*(5-len(actual)))
                v[993:1253]=[n for row in actual for n in row];v[1770]=len(order)
                assert not any(v[3122:3127])
                mapped={target_id(a,order):a for a in self._bindings}
                if None in mapped or len(mapped)!=len(self._bindings):raise InterfaceMismatch('Invalid physical target')
                self._bindings=mapped
                bits=tuple(i in mapped for i in range(len(f.supported_actions)))
                f=replace(f,state=replace(f.state,vector=tuple(v)),supported_actions=bits,policy_mask=bits if f.policy_mask is not None else None)
        self._public=f;return f
    def reset(self,*args,**kwargs):
        with self._lock:return self._publish(self.delegate.reset(*args,**kwargs))
    def reset_fixture(self,*args,**kwargs):
        with self._lock:return self._publish(self.delegate.reset_fixture(*args,**kwargs))
    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self._public is None or self._public.frame_id!=frame_id:raise StaleFrameError('Expired gremlin decision')
            return self._public.policy_mask
    def step(self,action,*,frame_id,action_version):
        with self._lock:
            f=self._public
            if f is None or f.frame_id!=frame_id:raise StaleFrameError('Expired gremlin decision')
            if action_version!=f.action_version:raise InterfaceMismatch('Different action version')
            if isinstance(action,bool) or not isinstance(action,Integral) or int(action) not in self._bindings:
                raise UnverifiedSemanticsError('Unsupported public action')
            return self._publish(self.delegate.step(self._bindings[int(action)],frame_id=frame_id,action_version=action_version))
