"""Show the witnessed A20 free max-HP result page on the current A193 game."""
from dataclasses import replace
from experiments.policy_neow_cards.session import page,require
from silent_env.action193 import POLICY_VERSION
from silent_env.observation import schema

FEATURE='+neow-free-maxhp-leave-v1'
RING=schema()['enums']['RelicId']['RING_OF_THE_SNAKE']+1
OFFER=(9,9,2,0,0,1)


class MaxHpMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            prior=self._current
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if (prior is None or prior.page!='NEOW_OFFERS' or action_id!=111 or
                after.page!='NEOW_RESULT_UNVERIFIED' or prior.state.vector[328:334]!=OFFER):
                return after
            old=prior.state.vector
            if (prior.engine_steps!=0 or old[:10]!=(59,66,99,0,1,20,1,0,10,6) or old[22:24]!=(13,1)
                or old[32:112]!=(RING,0)+(0,)*78 or old[1769]!=4):
                return after
            source=self._legacy._source
            raw=self._raw
            current=source.state.vector
            ref=raw.packet_sha256
            require(type(ref) is str and len(ref)==64 and all(c in '0123456789abcdef' for c in ref)
                and raw.choice_metadata.get('packet_sha256')==ref and raw is self._source._current
                and after is self._current and self._legacy._current is self._bound and source is self._inner._current
                and not source.done and not after.done and source.page=='DELEGATED'
                and prior.action_version==after.action_version==POLICY_VERSION
                and source.engine_steps==after.engine_steps==raw.engine_steps==self._source._env.steps==1
                and current[:10]==(65,72,99,0,1,20,5,0,10,0) and raw.state.vector==current
                and old[10:322]==current[10:322] and old[706:1769]==current[706:1769]
                and old[1770:2683]==current[1770:2683] and old[2748:2968]==current[2748:2968]
                and old[3114:]==current[3114:],'Unexpected free max-HP transaction, source frame or side effect')
            # Display the paid resources on the still-open native event. The already-held map stays behind Leave.
            v=list(old);v[:2]=current[:2]
            v[322:706]=[8,0,0,0,0,1]+[0]*378
            v[1769]=1
            v[2683:2748]=[2]+[0]*64
            v[2968:3114]=[2,1]+[0]*144
            result=page(source,'NEOW_RESULT',v,{110})
            result=replace(result,action_gaps=('other_neow_result_inputs_unverified',))
            return self._sync(self._legacy._cost_projection(self._legacy._version(result)),None)
