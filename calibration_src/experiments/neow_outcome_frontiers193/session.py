"""Public Neow Leave after a single boss swap with no pending choices."""
from dataclasses import replace

from experiments.common_relic193.rules import START,relic_id
from experiments.neow_talk_mask193.session import project as opening
from experiments.policy_neow_cards.session import page,require
from silent_env.action193 import POLICY_VERSION

NAMES=('VELVET_CHOKER','SOZU','WRIST_BLADE','ECTOPLASM','BUSTED_CROWN','RUNIC_DOME',
       'SACRED_BARK','SLAVERS_COLLAR','SNECKO_EYE')
BOSS=frozenset(relic_id(n) for n in NAMES)
RING=relic_id('RING_OF_THE_SNAKE')
CHECKED=((0,6),(10,322),(706,1769),(1770,2683),(2748,2968),(3114,3118))

def result(before, after):
    if not (len(before)==len(after)==3118 and before[:10]==(59,66,99,0,1,20,1,0,10,6)
            and before[16:24]==(2,0,0,0,0,0,13,1) and before[32:112]==(RING,0)+(0,)*78
            and before[706:732:2]==START and not any(before[707:732:2]) and not any(before[732:898])
            and before[1762]==1 and before[1769]==4 and before[340:346]==(9,19,7,0,0,1)
            and after[6:10]==(5,0,10,0) and after[32] in BOSS):
        return None
    public=list(before)
    public[32]=after[32]
    if any(tuple(public[lo:hi])!=after[lo:hi] for lo,hi in CHECKED):
        return None
    public[322:706]=(8,0,0,0,0,1)+(0,)*378
    public[1769]=1
    public[2683:2748]=(2,)+(0,)*64
    public[2968:3114]=(2,1)+(0,)*144
    return public

class BossSwapMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            prior=self._current
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if (prior is None or prior.page!='NEOW_OFFERS' or action_id!=113
                    or after.page!='NEOW_RESULT_UNVERIFIED' or prior.engine_steps):
                return after
            _,proof=opening(prior,'NEOW_OFFERS')
            if proof is None or not proof.game_legal_mask[113]:
                return after
            source=self._legacy._source
            values=result(prior.state.vector,source.state.vector)
            if values is None:
                return after
            raw=self._raw
            require(self._current is after and self._source._current is raw and self._legacy._current is self._bound
                    and source is self._inner._current and raw.state.vector==source.state.vector
                    and raw.packet_sha256==raw.choice_metadata['packet_sha256'] and len(raw.packet_sha256)==64
                    and source.page=='DELEGATED' and not source.done and not after.done
                    and source.engine_steps==after.engine_steps==raw.engine_steps==self._source._env.steps==1
                    and prior.action_version==after.action_version==POLICY_VERSION,
                    'Unbound opening swap or unsettled input')
            shown=page(source,'NEOW_RESULT',values,{110})
            frame=self._sync(self._legacy._cost_projection(self._legacy._version(shown)),None)
            self._current=replace(frame,policy_mask=frame.supported_actions,action_gaps=())
            return self._current

def make_session():
    from silent_env.silent_a20 import TargetLootEngine, make_session as previous
    class TestEngine(BossSwapMixin, TargetLootEngine):
        pass
    return previous(TestEngine())
