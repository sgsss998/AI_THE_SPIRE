"""Optional, retail-rule-equivalent A20 direct results. Dispatch through the same A193 owner."""
from dataclasses import replace
from experiments.compact_transitions193 import DecisionEngine as Parent, make_session as standard
from experiments.common_relic193.rules import relic_id,START
from experiments.policy_neow_cards.session import require,page
from silent_env.action193 import POLICY_VERSION

FEATURE='+neow-checked-direct-rules-v1'
RING=relic_id('RING_OF_THE_SNAKE')
KITE=relic_id('HOVERING_KITE')
BOSSES={KITE,relic_id('RUNIC_PYRAMID')}
BIRD=relic_id('BIRD_FACED_URN')

def public_delta(old,v,aid):
    if old[:10]!=(59,66,99,0,1,20,1,0,10,6) or old[22:24]!=(13,1) or old[32:112]!=(RING,0)+(0,)*78 or old[1769]!=4:
        return None
    if old[706:732:2]!=START or any(old[707:732:2]):return None
    selected=old[322+6*(aid-110):328+6*(aid-110)]
    if aid==113 and selected==(9,19,7,0,0,1) and v[32] in BOSSES:
        changes={32:v[32]}
    elif aid==112 and selected==(9,14,3,0,0,1) and v[34]==BIRD:
        changes={1:60,23:2,34:BIRD,1762:2}
    elif aid==112 and selected==(9,18,4,0,0,1):
        changes={0:71,1:78,2:0}
    else:
        return None
    result=list(old)
    for j,val in changes.items():result[j]=val
    if old[1762]!=1 or v[6:10]!=(5,0,10,0):
        return None
    # The raw supplement intentionally marks this group unknown as soon as Kite is owned.
    # Its fresh constructor initializes the turn flag to false; the other three relics are absent.
    expected=result.copy()
    if aid==113 and v[32]==KITE:
        if old[2770:2775]!=(2,0,0,0,0) or v[2770:2775]!=(0,0,0,0,0):return None
        expected[2770]=0
    for lo,hi in ((0,6),(10,322),(706,1769),(1770,2683),(2748,2968),(3114,3118)):
        if tuple(expected[lo:hi])!=v[lo:hi]:return None
    return result

class RemainingOpeningMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            prior=self._current
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if (prior is not None and prior.page=='NEOW_RESULT' and action_id==110
                    and prior.state.vector[32:36]==(KITE,0,0,0) and prior.state.vector[2770:2775]==(2,0,0,0,0)
                    and after.page=='DELEGATED' and prior.engine_steps==after.engine_steps==1
                    and after.state.vector[3:8]==(0,1,20,5,0) and after.state.vector[23]==1
                    and after.state.vector[32:112]==(KITE,0)+(0,)*78 and after.state.vector[2770:2775]==(0,0,0,0,0)):
                v=after.state.vector
                self._current=replace(after,state=replace(after.state,vector=(*v[:2770],2,*v[2771:])))
                return self._current
            if prior is None or prior.page!='NEOW_OFFERS' or prior.engine_steps or action_id not in (112,113) or after.page!='NEOW_RESULT_UNVERIFIED':
                return after
            source=self._legacy._source
            raw=self._raw
            result=public_delta(prior.state.vector,source.state.vector,action_id)
            if result is None:return after
            ref=raw.packet_sha256
            require(isinstance(ref,str) and len(ref)==64 and all(c in '0123456789abcdef' for c in ref)
                    and raw.choice_metadata.get('packet_sha256')==ref and raw is self._source._current and raw.state.vector==source.state.vector
                    and after is self._current and self._legacy._current is self._bound and source is self._inner._current
                    and not source.done and not after.done and source.page=='DELEGATED' and prior.action_version==after.action_version==POLICY_VERSION
                    and source.engine_steps==after.engine_steps==raw.engine_steps==self._source._env.steps==1,'Unbound opening result')
            result[322:706]=[8,0,0,0,0,1]+[0]*378
            result[1769]=1
            result[2683:2748]=[2]+[0]*64
            result[2968:3114]=[2,1]+[0]*144
            frame=replace(page(source,'NEOW_RESULT',result,{110}),action_gaps=('other_neow_result_inputs_unverified',))
            return self._sync(self._legacy._cost_projection(self._legacy._version(frame)),None)

class DecisionEngine(RemainingOpeningMixin,Parent):
    pass

class Session:
    def __init__(self,delegate):self.delegate=delegate
    def __getattr__(self,name):return getattr(self.delegate,name)
    @staticmethod
    def _tag(f):
        return replace(f,state=replace(f.state,state_version=f.state.state_version+FEATURE))
    def reset(self,*args,**kwargs):return self._tag(self.delegate.reset(*args,**kwargs))
    def reset_fixture(self,*args,**kwargs):return self._tag(self.delegate.reset_fixture(*args,**kwargs))
    def step(self,*args,**kwargs):return self._tag(self.delegate.step(*args,**kwargs))

def make_session(backing=None):
    b=DecisionEngine() if backing is None else backing
    if not isinstance(b,DecisionEngine):raise TypeError('The optional direct-opening rules require their own bound engine')
    return Session(standard(b))
