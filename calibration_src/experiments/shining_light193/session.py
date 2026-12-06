"""Experimental result projection for a survivable A20 Shining Light with an ordinary Silent deck."""
from dataclasses import replace
from experiments.compact_transitions193 import DecisionEngine,make_session as base
from experiments.common_relic193.rules import START,card_id,relic_id
from experiments.reward_sources193.session import SourceSetup
from experiments.public_hand_fees.session import SUFFIX
from experiments.policy_neow_cards.session import require
from silent_env.observation import schema

EVENT=schema()['enums']['Event']['SHINING_LIGHT']+1
FEATURE='+shining-light-ordinary-survivable-v1'
REVIEWED_UPGRADABLE=set(START[1:])|{card_id('OUTMANEUVER'),card_id('SNEAKY_STRIKE')}

def reviewed(v):
    cards=v[706:706+2*int(v[22])]
    if (v[3:10]!=(2,1,20,1,0,3,EVENT) or v[22] not in (13,14) or v[1]!=66 or not 20<v[0]<=66
            or v[32:112]!=(relic_id('RING_OF_THE_SNAKE'),0)+(0,)*78 or v[23]!=1
            or cards[0]!=START[0] or any(c not in REVIEWED_UPGRADABLE for c in cards[2::2]) or any(cards[1::2])
            or v[2968:2979]!=(2,0,129,20,0,0,0,0,0,0,2) or any(v[2979:3114])):
        return False
    return v[322:334]==(8,0,0,0,0,1,8,1,0,0,0,1) and not any(v[334:706])

class ShiningSetup(SourceSetup):
    def _capture(self,source):
        transition=self._transition
        output=super()._capture(source)
        values=output.state.vector
        if output.page=='DELEGATED' and reviewed(values):
            ids={j for j in range(110,170) if output.supported_actions[j]}
            if ids=={110,111} and values[1769] in (2,16):
                self._current=replace(output,state=replace(output.state,vector=values[:1769]+(2,)+values[1770:]))
                return self._current
        if not (output.page=='EVENT_RESULT_UNVERIFIED' and not output.done and self._event_pending and transition):
            return output
        original,action,offer=transition
        if (offer is None or offer.name!='Shining Light' or offer.physical!=0 or action!=81 or not reviewed(offer.vector)):
            return output
        v=offer.vector;w=source.state.vector
        require(self._source_id==source.frame_id and source is self._delegate._current and
                original.engine_steps+1==source.engine_steps==output.engine_steps,
                'Event receipt and just-executed action did not belong to the same game')
        if (w[0]!=v[0]-20 or w[1:6]!=v[1:6] or w[6:10]!=(5,0,3,0) or w[10:26]!=v[10:26]
                or w[32:112]!=v[32:112] or w[706:898:2]!=v[706:898:2] or w[1762:1769]!=v[1762:1769]
                or w[1770:2683]!=v[1770:2683] or w[2748:2968]!=v[2748:2968] or w[3114:]!=v[3114:]):
            return output
        changed=[j for j in range(96) if v[707+2*j]!=w[707+2*j]]
        if len(changed)!=2 or any(not 1<=j<v[22] or w[707+2*j]!=1 for j in changed):
            return output
        # Revealed changes are visible on the player's result page. The map remains behind Leave.
        public=list(v);public[0]=w[0];public[706:898]=w[706:898]
        public[322:706]=[8,0,0,0,0,1]+[0]*378
        public[1769]=1;public[2683:2748]=[2]+[0]*64;public[2968:3114]=[2,1]+[0]*144
        self._current=replace(output,state=replace(output.state,vector=tuple(public)),page='EVENT_RESULT',
            supported_actions=tuple(i==110 for i in range(189)),policy_mask=None,action_gaps=('event_result_full_mask_unverified',))
        return self._current

class ShiningEngine(DecisionEngine):
    setup_class=ShiningSetup

    def __init__(self):
        super().__init__()
        require(type(self._inner.delegate) is SourceSetup and self._current is None,'Expected a fresh combined game')
        self._inner.delegate=self.setup_class(core=self._inner._core)

class ShiningSession:
    def __init__(self,backing=None):
        if backing is not None and not isinstance(backing,ShiningEngine):
            raise TypeError('Expected the Shining Light event adapter')
        self.delegate=base(backing if backing is not None else ShiningEngine())
    @staticmethod
    def _view(f):
        version=f.state.state_version
        require(version.endswith(SUFFIX) and FEATURE not in version,'Unexpected observation version')
        return replace(f,state=replace(f.state,state_version=version.removesuffix(SUFFIX)+FEATURE+SUFFIX))
    def reset(self,*args,**kw):return self._view(self.delegate.reset(*args,**kw))
    def reset_fixture(self,*args,**kw):return self._view(self.delegate.reset_fixture(*args,**kw))
    def step(self,*args,**kw):return self._view(self.delegate.step(*args,**kw))
    def real_action_mask(self,**kw):return self.delegate.real_action_mask(**kw)
    def route_columns(self,**kw):return self.delegate.route_columns(**kw)
