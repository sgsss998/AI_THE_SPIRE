"""A reviewed Neow two-card GRID backed by the same lower-level A193 game."""
from dataclasses import replace
from numbers import Integral
from uuid import uuid4
from experiments.action193_grid.session import CompactPolicySession as A193, permitted, witness
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.policy_neow_cards.session import require
from silent_env.action193 import POLICY_VERSION
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from .kernel import rules

ROWS=322
DECK=706
REFERENCES=2683


class CompactPolicySession(A193):
    def __init__(self):
        super().__init__()
        self._transform=None

    def reset(self,seed,**kwargs):
        with self._lock:
            self._transform=None
            return super().reset(seed,**kwargs)

    def reset_fixture(self,request):
        with self._lock:
            self._transform=None
            return super().reset_fixture(request)

    def _publish_transform(self,parent,page,vector,ids):
        self._current=replace(parent,frame_id=str(uuid4()),page=page,
            state=replace(parent.state,vector=tuple(vector)),supported_actions=permitted(ids),policy_mask=None,
            action_gaps=('neow_transform_optional_inputs_unverified',))
        return self._current

    def _available(self,f):
        if f.page!='NEOW_OFFERS' or f.engine_steps!=0 or f.state.vector[334:336]!=(9,17):
            return f
        drawback=int(f.state.vector[336])
        if not (drawback in (3,4,6) and f.state.vector[337:340]==(0,0,1)
                and self._raw is self._source._current and self._source.verified_opening()
                and rules().eligible(self._source._env,drawback)):
            return f
        active=list(f.supported_actions)
        require(not active[112] and f.policy_mask is None,"Neow transform contract changed")
        active[112]=True
        self._current=replace(f,supported_actions=tuple(active),action_gaps=tuple(x for x in f.action_gaps
                               if x!='kernel_neow_outcome_unverified_slot_2'))
        return self._current

    def _refresh(self,previous,action):
        src=self._source
        raw=src._capture();inner=self._inner
        core=inner._core
        core._current=_model_frame(raw)
        stack=inner.delegate
        stack._transition=(previous,action,None)
        try:
            parent=inner._sync(stack._capture(core._current))
        finally:
            stack._transition=None
        self._sync(self._publish_inner(parent),None)
        return raw,self._current

    def _open(self,before):
        drawback=int(before.state.vector[336]);src=self._source
        prior=self._raw;engine=src._env
        require(drawback in (3,4,6) and prior is src._current and self._legacy._current is self._bound and
                rules().eligible(engine,drawback),"Offer no longer matches the kernel")
        self._current=None
        require(rules().open(engine,drawback),"Transform decision did not advance")
        raw,frame=self._refresh(prior,83)
        v=frame.state.vector;old=before.state.vector
        cost={3:(59,60,99),4:(59,66,0),6:(44,66,99)}[drawback]
        require(v[:3]==cost and v[3:10]==(0,1,20,4,0,10,0) and v[26:29]==(1,2,0)
                and v[22:24]==(13,1) and v[32:112]==old[32:112] and v[DECK:898]==old[DECK:898],
                "Starting cost, deck or transformation layout disagrees")
        live=witness().describe(engine)
        cards=tuple((int(c),int(u),int(pos)) for c,u,pos in live['rows'])
        require(live['selected']==0 and live['required']==2 and live['task']==1 and live['steps']==1
                and tuple(x[2] for x in cards)==tuple(range(1,13))
                and raw.packet_sha256 and raw.packet_sha256==raw.choice_metadata['packet_sha256'],
                "Two-card grid is not bound to the ordered opening deck")
        for i,(c,u,pos) in enumerate(cards):
            row=raw.choice_metadata['choices'][i]
            require((c+1,u)==v[DECK+2*pos:DECK+2*pos+2] and (1,c+1,u,0,0,1)==v[ROWS+6*i:ROWS+6*i+6]
                    and row['slot']==i and row['sim_action']==81+i and row['legal'] and raw.backend_mask[81+i],
                    "Physical card and visible grid ref disagree")
        self._transform=dict(source=raw,base=frame,cards=cards,first=None,cost=drawback)
        return self._grid_page()

    def _grid_page(self):
        t=self._transform;v=list(t['base'].state.vector);cards=t['cards'];pick=t['first']
        if pick is not None:
            v[28]=1
            v[ROWS+6*pick+3]=1
        v[REFERENCES:REFERENCES+65]=[2]+[203+pos for c,u,pos in cards]+[0]*(64-len(cards))
        f=self._publish_transform(t['base'],'NEOW_TRANSFORM_GRID',v,range(110,110+len(cards)))
        # Both native preselection and toggled rows attest all 193 domains on this fixed, empty-pouch picker.
        self._current=replace(f,policy_mask=f.supported_actions,action_gaps=())
        return self._current

    def _choose(self,slot):
        t=self._transform;engine=self._source._env
        require(t['source'] is self._raw is self._source._current and engine.steps==1,
                "Transformation source drifted since the observed choice")
        first=t['first']
        if first is None or first==slot:
            t['first']=None if slot==first else slot
            return self._grid_page()
        cards=t['cards']
        ordered=(cards[first][2],cards[slot][2])
        before=self._raw
        self._current=None
        for i,pos in enumerate(ordered):
            live=witness().describe(engine);matches=[j for j,x in enumerate(live['rows']) if x[2]==pos]
            require(len(matches)==1 and rules().pick(engine,matches[0],pos,i),"Could not apply verified permanent card")
            raw,parent=self._refresh(before,81+matches[0])
            before=raw
        old=t['base'].state.vector;now=parent.state.vector
        remaining=[tuple(old[k:k+2]) for k in range(DECK,DECK+26,2) if (k-DECK)//2 not in ordered]
        new=[tuple(now[k:k+2]) for k in range(DECK,898,2) if now[k]]
        require(engine.steps==3 and now[6]==5 and now[:3]==old[:3] and now[32:112]==old[32:112]
                and now[22]==len(new)==13+int(t['cost']==5) and new[:11]==remaining,
                "Settlement disagrees with the original deck instances or costs")
        t['map']=parent
        v=list(old);v[6]=1;v[9]=6;v[26:29]=[0]*3
        v[22]=now[22];v[DECK:898]=now[DECK:898];v[1763]=now[1763]
        v[ROWS:706]=[8,0,0,0,0,1]+[0]*378;v[1769]=1
        v[REFERENCES:REFERENCES+65]=[2]+[0]*64
        v[2968:3114]=[2,1]+[0]*144
        return self._publish_transform(parent,'NEOW_TRANSFORM_LEAVE',v,(110,))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            if f is None or frame_id!=f.frame_id:raise StaleFrameError('Expected current Neow transformation frame')
            if action_version!=POLICY_VERSION:raise InterfaceMismatch('Expected A193')
            if type(action_id) is bool or not isinstance(action_id,Integral) or not 0<=action_id<193 or not f.supported_actions[action_id]:
                raise UnverifiedSemanticsError('Unsupported action at this bound frame')
            if f.page=='NEOW_OFFERS' and f.state.vector[335]==17 and action_id==112:
                return self._open(f)
            if f.page=='NEOW_TRANSFORM_GRID':
                return self._choose(action_id-110)
            if f.page=='NEOW_TRANSFORM_LEAVE':
                m=self._transform['map']
                require(self._raw is self._source._current and self._source._env.steps==m.engine_steps==3,'Bound result changed')
                self._transform=None
                self._current=m
                return m
            return self._available(super().step(action_id,frame_id=frame_id,action_version=action_version))
