"""Seven real monster positions after both large descendants split. Two rows and both target coordinates append to the contract."""
from dataclasses import replace
from numbers import Integral
from threading import RLock
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ..dome import descendants as first
from ..death_family import session as family

ORDER=(0,-1,1,2,-1,-1,3)
MEDIUM=(first.MEDIUM[0],first.MEDIUM[0],first.MEDIUM[1],first.MEDIUM[1])
GHOST_SLOTS=(1,4,5)
TAG='+double-split-seven-v1'
OLD=193
WIDTH=223
SUFFIX=106

def coordinate(action):
    """Turn one kernel-coordinate policy action into one real-list coordinate."""
    if 10<=action<60:
        store,item=divmod(action-10,10);pos=ORDER.index(store)
        return 10+10*pos+item if pos<5 else OLD+(pos-5)*10+item
    if 75<=action<100:
        store,item=divmod(action-75,5);pos=ORDER.index(store)
        return 75+5*pos+item if pos<5 else OLD+20+(pos-5)*5+item
    return action


def layout(mark,latest,source,raw,action):
    if mark:return mark
    if latest is None or action!=170:return None
    v,w=latest.state.vector,source.state.vector
    if v[3:10]!=w[3:10] or latest.engine_steps+1!=source.engine_steps or w[902]!=v[902]+1:return None
    previous=first.HOUSE.ROWS(v);ids=tuple(r[0] for r in previous)
    spike,acid=first.LARGE;boss=first.HOUSE.PARENT
    patterns=((spike,MEDIUM[2],boss,acid,MEDIUM[3]),(MEDIUM[0],spike,MEDIUM[1],boss,acid),(spike,boss,acid,0,0))
    if ids not in patterns:return None
    ghosts=[]
    for sid,wire in enumerate((spike,boss,acid)):
        row=previous[ids.index(wire)]
        if row[4:7]==(1,0,0) and row[1]==0:
            ghosts.append(row);continue
        if wire==boss or row[4:7]!=(0,0,1):return None
        child=raw[0 if sid==0 else 2];sibling=raw[1 if sid==0 else 3]
        hp=row[1]-row[first.base.POISON]
        if not (0<hp<=row[2]//2 and hp==child[2]==sibling[2]):return None
        # The unselectable parent has completed its split. The dead-row convention matches existing single splits.
        intent=first.HIDDEN if first.DOME in w[32:112:2] else first.HOUSE.SPLIT_INTENT
        ghosts.append((wire,0,row[2],0,1,0,0,intent,0,0,*([0]*42)))
    return tuple(ghosts)

class SevenPositions:
    def __init__(self,owner,engine):
        self.delegate,self.engine=owner,engine
        self._lock=RLock();self.public=self.original=self.ghosts=None;self.reverse={}
        node=owner
        while not isinstance(node,family.r3.TransitionSession):
            node=next((vars(node)[k] for k in ('delegate','base','owner') if k in vars(node)),None)
            if node is None:raise InterfaceMismatch('Missing combat session')
        self.pages=node.pages
        if self.pages._source is not None:raise InterfaceMismatch('Attach before reset')
        self.verified_layout=False
        self.old_publish=self.pages._publish;self.pages._publish=self._capture
    def __getattr__(self,name):return getattr(self.delegate,name)
    def _capture(self,source):
        self.verified_layout=False
        output=self.old_publish(source);v=source.state.vector
        if source.done or v[4:9]!=(1,20,9,1,7):
            self.ghosts=None;return output
        rows=first.HOUSE.ROWS(v);raw=self.engine._raw;env=self.engine._source._env
        if tuple(z[0] for z in rows)!=(*MEDIUM,0):
            self.ghosts=None;return output
        if raw is not self.engine._source._current or raw.engine_steps!=source.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return output
        w=family.r3.ordinary.observer().inspect(env)
        if (tuple(w['physical_order'])!=ORDER or w['steps']!=source.engine_steps or len(w['rows'])!=4 or not w['in_battle']
                or any((family.MONSTERS[a['id']]+1,a['hp'],a['max'],a['block'])!=z[:4] or a['targetable']!=bool(z[6])
                    or a['half_dead'] or a['escaping'] or a['will_escape'] for a,z in zip(w['rows'],rows))):return output
        self.ghosts=layout(self.ghosts,self.public,source,rows,getattr(self.pages,'_last_action',None))
        if self.ghosts is None:return output
        self.verified_layout=True
        if (source.page!='DELEGATED' or source.action_gaps or w['over'] or not w['undecided'] or source.policy_mask!=source.supported_actions
                or any(w[k] for k in ('card_queue','end_queued','turn_ended','has_horn','has_specimen'))):return output
        hand=w['input']==2 and raw.hand_order.active;dead={i for i,a in enumerate(w['rows']) if not a['targetable']}
        if not (hand or w['input']==1 and not w['queue']):return output
        if any(w['rows'][i]['hp'] or w['rows'][i]['block'] or any(w['rows'][i]['powers'].get(n,0)!=rows[i][j] for n,j in family.STATUS.items()) for i in dead):return output
        if not family.checked_bindings(source,raw,env,dead,hand):return output
        gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        self.pages.phase=family.r3.phase.CLEAR
        self.pages._current=replace(output,supported_actions=source.supported_actions,policy_mask=None if gaps else source.policy_mask,action_gaps=gaps)
        return self.pages._current
    def _project(self,f):
        self.original=f
        v=list(f.state.vector);extra=[0]*SUFFIX;actions={a:a for a,on in enumerate(f.supported_actions) if on}
        gaps=f.action_gaps
        expected=not f.done and v[4:9]==[1,20,9,1,7] and tuple(z[0] for z in first.HOUSE.ROWS(v))==(*MEDIUM,0)
        if self.verified_layout and self.ghosts is not None and expected:
            stored=first.HOUSE.ROWS(v);g=iter(self.ghosts)
            rows=[stored[j] if j>=0 else next(g) for j in ORDER]
            v[993:1253]=[x for z in rows[:5] for x in z];v[1770]=7
            moves=v[3168:3173];ordered=[moves[j] if j>=0 else 0 for j in ORDER]
            v[3168:3173]=ordered[:5];extra=[x for z in rows[5:] for x in z]+ordered[5:]
            mapped={coordinate(a):a for a in actions}
            if len(mapped)!=len(actions):raise InterfaceMismatch('Duplicate physical target')
            actions=mapped
        elif expected:
            actions={};gaps=('unwitnessed_double_split_ancestry',)
        self.reverse=actions;mask=tuple(i in actions for i in range(WIDTH))
        self.public=replace(f,state=replace(f.state,vector=tuple(v+extra),state_version=f.state.state_version+TAG),
                            supported_actions=mask,policy_mask=mask if f.policy_mask is not None and not gaps else None,
                            action_version=f.action_version+TAG,action_gaps=gaps)
        return self.public
    def reset(self,*args,**kwargs):
        with self._lock:
            self.ghosts=self.public=None
            return self._project(self.delegate.reset(*args,**kwargs))
    def reset_fixture(self,*args,**kwargs):
        with self._lock:
            self.ghosts=self.public=None
            return self._project(self.delegate.reset_fixture(*args,**kwargs))
    def from_storage(self,policy_id):
        # The underlying session already resolves earlier physical reorderings before the second split.
        if self.ghosts is not None:
            return next((public for public,stored in self.reverse.items() if stored==policy_id),None)
        delegate=getattr(self.delegate,'from_storage',None)
        return delegate(policy_id) if delegate else policy_id

    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self.public is None or self.public.frame_id!=frame_id:raise StaleFrameError('Expired seven-position frame')
            return self.public.policy_mask
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            if self.public is None or self.public.frame_id!=frame_id:raise StaleFrameError('Expired seven-position frame')
            if action_version!=self.public.action_version:raise InterfaceMismatch('Different target coordinates')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or action_id not in self.reverse:
                raise UnverifiedSemanticsError('No public action targets this position')
            return self._project(self.delegate.step(self.reverse[action_id],frame_id=frame_id,action_version=self.original.action_version))

def attach(session,engine):return SevenPositions(session,engine)
