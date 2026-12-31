"""Retain the prior original monster objects when the leader's second rally grows the list from five to seven."""
from dataclasses import replace
from numbers import Integral
from threading import RLock
from ...death_family import session as death
from ...deep_state.gremlin_leader import session as leader
from ...double_split.coordinates import decode,encode
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

BEFORE=(1,-1,2,-1,3)
ORDER=(0,1,-1,2,-1,-1,3)
SOURCES=(0,1,3,6)
GHOSTS=(2,4,5)
EXTENSION=3323
TAG='+gremlin-second-rally-v1'
IDS=death.MONSTERS
GREMLINS={IDS[n]+1 for n in leader.GREMLINS}
EXPECTED=('FAT_GREMLIN','FAT_GREMLIN','MAD_GREMLIN','GREMLIN_LEADER')
PREVIOUS=('FAT_GREMLIN','SNEAKY_GREMLIN','FAT_GREMLIN','MAD_GREMLIN','GREMLIN_LEADER')

def saved_corpses(previous,source,previous_order,aid):
    if (previous is None or previous_order!=BEFORE or aid!=170 or previous.state.vector[1770]!=5 or
        previous.state.vector[3:10]!=source.state.vector[3:10] or previous.engine_steps+1!=source.engine_steps
        or previous.state.vector[902]+1!=source.state.vector[902]):return None
    prior=death.r3.ordinary.rows(previous.state.vector)
    if tuple(row[0] for row in prior)!=tuple(IDS[n]+1 for n in PREVIOUS) or not (prior[0][6] and prior[4][6]):return None
    ghosts=tuple(prior[j] for j in (1,2,3))
    if any(row[1] or row[3] or row[2]<=0 or row[4:7]!=(1,0,0) for row in ghosts):return None
    # The retained dead objects have no active powers, intent damage or target rights in the original.
    return tuple((r[0],0,r[2],0,1,0,0,0,0,0,*([0]*42)) for r in ghosts)

def valid_entities(source,raw,physical):
    if (not leader.encounter(source.state.vector) or raw.state.vector[993:1253]!=source.state.vector[993:1253] or
        physical['steps']!=source.engine_steps or tuple(physical['physical_order'])!=ORDER or
        tuple(a['id'] for a in physical['rows'])!=EXPECTED):return False
    rows=death.r3.ordinary.rows(source.state.vector)
    return all((IDS[a['id']]+1,a['hp'],a['max'],a['block'])==r[:4] and a['targetable']==bool(r[6]) and
        not (a['half_dead'] or a['escaping'] or a['will_escape']) for a,r in zip(physical['rows'],rows[:4],strict=True))

def coordinate(a,order):
    addr=decode(a)
    if addr is None:return a
    if addr.target not in order:raise InterfaceMismatch('No live storage object for targeted action')
    return encode(addr.kind,addr.item,order.index(addr.target))

class Session:
    def __init__(self,owner,e):
        self.delegate=owner;self.engine=e;self._lock=RLock();self.current=self.original=None;self.reverse={}
        chain=[];layer=owner
        while layer is not None:
            chain.append(layer)
            layer=next((vars(layer)[n] for n in ('delegate','owner','base') if n in vars(layer)),None)
        internal=next(x for x in chain if isinstance(x,leader.Session))
        self.pages=next(x.pages for x in chain if isinstance(x,death.r3.TransitionSession))
        if self.pages._source is not None:raise InterfaceMismatch('Must attach before reset')
        self.seen=();self.corpses=None;self.active=False;self.valid=False
        low=self.pages._publish;outer=internal._publish
        def capture(f):
            previous=internal._public;old_order=self.seen;self.seen=();self.active=False;self.valid=False
            out=low(f)
            raw=e._source._current
            if (f.done or raw is None or e._raw is not raw or raw.engine_steps!=f.engine_steps or not leader.encounter(f.state.vector)):
                self.corpses=None;return out
            w=death.r3.ordinary.observer().inspect(e._source._env);order=tuple(w['physical_order']);self.seen=order
            if order!=ORDER:self.corpses=None;return out
            if not valid_entities(f,raw,w):self.corpses=None;return out
            if old_order!=ORDER:self.corpses=saved_corpses(previous,f,old_order,getattr(self.pages,'_last_action',None))
            if self.corpses is None:return out
            self.active=True
            if (f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions or not w['in_battle'] or
                w['over'] or not w['undecided'] or any(w[k] for k in ('card_queue','end_queued','turn_ended','has_horn','has_specimen'))):return out
            hand=raw.hand_order.active and w['input']==2
            if not (hand or w['input']==1 and not w['queue']):return out
            dead={i for i,a in enumerate(w['rows']) if not a['targetable']}
            if not death.checked_bindings(f,raw,e._source._env,dead,hand):return out
            self.valid=True;self.pages.phase=death.r3.phase.CLEAR
            gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
            self.pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
            return self.pages._current
        def keep_storage(f):
            result=outer(f)
            if self.active and self.valid:
                internal._bindings={a:a for a,on in enumerate(f.supported_actions) if on};internal._public=f
                return f
            return result
        self.pages._publish=capture;internal._publish=keep_storage
    def __getattr__(self,name):return getattr(self.delegate,name)
    def project(self,f):
        self.original=f
        edges={a:a for a,on in enumerate(f.supported_actions) if on};v=list(f.state.vector)
        if self.active and not f.done and v[4:9]==[2,20,9,1,4]:
            if len(v)<EXTENSION+106 or any(v[EXTENSION:EXTENSION+106]):raise InterfaceMismatch('Seven physical rows are already occupied')
            rows=death.r3.ordinary.rows(v);ghost=iter(self.corpses)
            actors=[next(ghost) if slot<0 else rows[slot] for slot in ORDER]
            moves=[0 if slot<0 else v[3168+slot] for slot in ORDER]
            v[993:1253]=[x for row in actors[:5] for x in row];v[1770]=7;v[3168:3173]=moves[:5]
            v[EXTENSION:EXTENSION+106]=[x for row in actors[5:] for x in row]+moves[5:]
            edges={coordinate(a,ORDER):a for a in edges}
            if len(edges)!=sum(f.supported_actions) or any(i>=len(f.supported_actions) for i in edges):raise InterfaceMismatch('Ambiguous Gremlin targets')
        self.reverse=edges;mask=tuple(a in edges for a in range(len(f.supported_actions)))
        self.current=replace(f,state=replace(f.state,vector=tuple(v),state_version=f.state.state_version+TAG),
                             supported_actions=mask,policy_mask=mask if f.policy_mask is not None else None)
        return self.current
    def reset(self,*a,**kw):
        with self._lock:
            self.seen=();self.active=False;self.corpses=None
            return self.project(self.delegate.reset(*a,**kw))
    def reset_fixture(self,*a,**kw):
        with self._lock:
            self.seen=();self.active=False;self.corpses=None
            return self.project(self.delegate.reset_fixture(*a,**kw))
    def from_storage(self,a):
        underlying=getattr(self.delegate,'from_storage',lambda n:n)(a)
        return next((key for key,val in self.reverse.items() if val==underlying),None)
    def real_action_mask(self,*,frame_id):
        if self.current is None or self.current.frame_id!=frame_id:raise StaleFrameError('Expired Gremlin frame')
        return self.current.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            if self.current is None or self.current.frame_id!=frame_id:raise StaleFrameError('Expired Gremlin frame')
            if action_version!=self.current.action_version:raise InterfaceMismatch('Wrong action version')
            if not isinstance(a,Integral) or isinstance(a,bool) or a not in self.reverse:raise UnverifiedSemanticsError('Unavailable Gremlin action')
            return self.project(self.delegate.step(self.reverse[a],frame_id=self.original.frame_id,action_version=self.original.action_version,**kw))
