"""Publish acquired, publicly visible common relics on Neow's Leave screen."""
from dataclasses import replace

from experiments.policy_neow_cards.session import page, require
from silent_env.action193 import POLICY_VERSION
from .rules import ATTACK, COUNTERS, OFFER, START, relic_id

FEATURE="+neow-common-relic-leave-v1"

def settled_change(old,current):
    """Check the standard A20 deck and restrict the delta to this acquisition and verified on-equip effects."""
    if (old[:10]!=(59,66,99,0,1,20,1,0,10,6) or current[:10]!=(59,66,99,0,1,20,5,0,10,0)
            or old[22:24]!=(13,1) or current[22:24]!=(13,2) or old[1762]!=1 or current[1762]!=2
            or old[32:112]!=(relic_id('RING_OF_THE_SNAKE'),0)+(0,)*78
            or current[32:34]!=old[32:34] or any(current[36:112])
            or old[1769]!=4 or old[706:732:2]!=START or any(old[707:732:2])):
        return False
    relic,counter=current[34:36]
    if relic not in COUNTERS or counter!=COUNTERS[relic]:
        return False
    upgrades=[i for i,(a,b) in enumerate(zip(old[707:732:2],current[707:732:2],strict=True)) if a!=b]
    if relic==relic_id('WHETSTONE'):
        if len(upgrades)!=2 or any(START[i] not in ATTACK or current[707+2*i]!=1 for i in upgrades):
            return False
    elif upgrades:
        return False
    return (old[10:23]==current[10:23] and old[24:34]==current[24:34]
            and old[36:322]==current[36:322] and old[706:732:2]==current[706:732:2]
            and old[732:1762]==current[732:1762] and old[1763:1769]==current[1763:1769]
            and old[1770:2683]==current[1770:2683] and old[2748:2968]==current[2748:2968]
            and old[3114:]==current[3114:])

class CommonRelicMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            prior=self._current
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if (prior is None or prior.page!='NEOW_OFFERS' or prior.engine_steps or action_id!=111
                    or prior.state.vector[328:334]!=OFFER or after.page!='NEOW_RESULT_UNVERIFIED'):
                return after
            source=self._legacy._source
            raw=self._raw
            current=source.state.vector
            old=prior.state.vector
            if not settled_change(old,current):
                return after
            ref=raw.packet_sha256
            require(type(ref) is str and len(ref)==64 and all(c in '0123456789abcdef' for c in ref)
                    and raw.choice_metadata.get('packet_sha256')==ref and raw is self._source._current
                    and after is self._current and self._legacy._current is self._bound and source is self._inner._current
                    and not source.done and not after.done and source.page=='DELEGATED'
                    and prior.action_version==after.action_version==POLICY_VERSION
                    and source.engine_steps==after.engine_steps==raw.engine_steps==self._source._env.steps==1
                    and raw.state.vector==current,'Common relic result does not match the current game frame')
            # Start from the offer. The prepared map must stay invisible until the player clicks Leave.
            public=list(old)
            public[23]=current[23]
            public[34:36]=current[34:36]
            public[706:732]=current[706:732]
            public[1762]=current[1762]
            public[322:706]=[8,0,0,0,0,1]+[0]*378
            public[1769]=1
            public[2683:2748]=[2]+[0]*64
            public[2968:3114]=[2,1]+[0]*144
            result=replace(page(source,'NEOW_RESULT',public,{110}),action_gaps=('other_neow_result_inputs_unverified',))
            return self._sync(self._legacy._cost_projection(self._legacy._version(result)),None)
