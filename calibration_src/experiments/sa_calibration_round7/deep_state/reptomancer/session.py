"""Use the original monster list for the Reptomancer and up to four occupied dagger slots."""
from dataclasses import replace
from ...combat_edges.last_stops.poison_split.descendants import NativeRows
from ...death_family import session as family
from ..gremlin_leader.session import target_id
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError

REPTILE=family.MONSTERS['REPTOMANCER']+1

def inspect(engine,frame,allow_seven=False):
    v=frame.state.vector;raw=engine._raw
    if (frame.done or v[4:9]!=(3,20,9,1,4) or v[1097]!=REPTILE or raw is not engine._source._current
            or raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=v[993:1253]):return None
    w=family.r3.ordinary.observer().inspect(engine._source._env);actors=w['rows'];order=w['physical_order']
    if (w['steps']!=frame.engine_steps or not w['in_battle'] or not w['undecided'] or w['over'] or not 3<=len(order)<=(7 if allow_seven else 5)
            or len(actors)!=5 or 2 not in order or len(set(i for i in order if i>=0))!=sum(i>=0 for i in order) or min(order)<-1 or max(order)>4
            or not allow_seven and -1 in order and order!=[1,2,3,4,-1]
            or any(w[k] for k in ('has_horn','has_specimen','card_queue','end_queued','turn_ended'))):return None
    if w['turn']==0 and order!=[1,2,4]:return None
    for i,(m,r) in enumerate(zip(actors,family.r3.ordinary.rows(v))):
        name=('REPTOMANCER' if i==2 else 'DAGGER') if i in order else 'INVALID = 0'
        if (m['id']!=name or (m['hp'],m['max'],m['block'])!=r[1:4] or bool(r[6])!=m['targetable'] or
                m['half_dead'] or m['escaping'] or m['will_escape']):return None
        if i not in order and (m['hp'] or m['max'] or m['block'] or m['targetable'] or m['powers']):return None
        if i in order and (m['max']<=0 or m['targetable']!=(m['hp']>0)):return None
    return w

class Session(NativeRows):
    def __init__(self,owner,engine):
        super().__init__(owner,engine)
        layer=owner
        while not isinstance(layer,family.r3.TransitionSession):
            layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
            if layer is None:raise InterfaceMismatch('Missing battle owner')
        pages=layer.pages;previous=pages._publish
        if layer._frame is not None or getattr(pages,'_reptomancer_order',False):raise InterfaceMismatch('Install before reset')
        self.order=None;self.ghost=None;self.unknown=False
        def show(f):
            prior=pages._source;old_order=self.order
            self.order=None;self.unknown=False;r=previous(f);w=inspect(engine,f)
            if f.done or f.state.vector[4:9]!=(3,20,9,1,4) or f.state.vector[1097]!=REPTILE:
                self.ghost=None;return r
            self.unknown=True
            if w is None:return r
            order=w['physical_order']
            if -1 in order:
                if old_order!=order or self.ghost is None:
                    if (old_order!=[1,2,4] or prior is None or pages._last_action!=170 or
                            prior.state.vector[3:8]!=f.state.vector[3:8] or f.state.vector[902]!=prior.state.vector[902]+1):return r
                    corpse=family.r3.ordinary.rows(prior.state.vector)[4]
                    if (corpse[0]!=family.MONSTERS['DAGGER']+1 or not corpse[2] or corpse[1] or
                            corpse[3:10]!=(0,1,0,0,0,0,0)):return r
                    self.ghost=(*corpse[:10],*([0]*42))
            else:self.ghost=None
            self.unknown=False;self.order=order
            if f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions:return r
            raw=engine._raw;hand=w['input']==2 and raw.hand_order.active
            dead={i for i,m in enumerate(w['rows']) if not m['targetable']}
            if not (hand or w['input']==1 and not w['queue']) or not family.checked_bindings(f,raw,engine._source._env,dead,hand):return r
            gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
            pages.phase=family.r3.phase.CLEAR
            pages._current=replace(r,supported_actions=f.supported_actions,policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
            return pages._current
        pages._publish=show;pages._reptomancer_order=True
    def _project(self,f):
        self._reverse=None;self._latest=f
        if self.unknown:
            empty=(False,)*len(f.supported_actions)
            self._latest=replace(f,supported_actions=empty,policy_mask=None,action_gaps=('reptomancer_original_positions_unverified',))
            self._reverse={}
            return self._latest
        if self.order is None:return f
        order=self.order;rows=family.r3.ordinary.rows(f.state.vector);v=list(f.state.vector)
        visible=[self.ghost if j<0 else rows[j] for j in order]+[(0,)*52]*(5-len(order))
        v[993:1253]=[n for row in visible for n in row];v[1770]=len(order)
        reverse={target_id(i,order):i for i,b in enumerate(f.supported_actions) if b}
        if None in reverse or len(reverse)!=sum(f.supported_actions):raise InterfaceMismatch('Cannot map dagger to original target')
        self._reverse=reverse
        bits=tuple(i in reverse for i in range(len(f.supported_actions)))
        self._latest=replace(f,state=replace(f.state,vector=tuple(v)),supported_actions=bits,policy_mask=None if f.policy_mask is None else bits)
        return self._latest
    def from_storage(self,a):
        translated=getattr(self.delegate,'from_storage',lambda i:i)(a)
        return translated if self._reverse is None else next((k for k,v in self._reverse.items() if v==translated),None)
    def real_action_mask(self,*,frame_id):
        if self._latest is None or self._latest.frame_id!=frame_id:raise StaleFrameError('The target list changed')
        return self._latest.policy_mask
