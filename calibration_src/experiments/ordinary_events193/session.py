"""Typed public costs, capped healing, and a separately bound Leave for two ordinary event options."""
from dataclasses import replace
from experiments.shining_light193.session import ShiningEngine,ShiningSession,ShiningSetup
from experiments.common_relic193.rules import relic_id
from experiments.public_hand_fees.session import SUFFIX
from experiments.policy_neow_cards.session import require
from silent_env.observation import schema

CLERIC=schema()['enums']['Event']['THE_CLERIC']+1
GOOP=schema()['enums']['Event']['WORLD_OF_GOOP']+1
RING=relic_id('RING_OF_THE_SNAKE')
COFFEE=relic_id('COFFEE_DRIPPER')

def kind(v):
    if (v[6:9]!=(1,0,3) or v[4:6]!=(1,20) or v[3]<1 or v[2968:2970]!=(2,0)
            or v[23]!=1 or v[32] not in (RING,COFFEE) or any(v[33:112])):
        return None
    if (v[9]==CLERIC and v[2]>=75 and v[2970:2979]==(10,0,35,0,16,0,0,0,0)
            and v[2979:2988]==(130,0,75,0,0,0,0,0,1) and v[1]==66):
        return 'cleric'
    if (v[9]==GOOP and v[2980]==0 and v[2979]==2 and 0<=v[2981]<=v[2] and not any(v[2982:2988])):
        return 'goop'
    return None

class Resources(ShiningSetup):
    def _capture(self,source):
        transition=self._transition
        output=super()._capture(source)
        v=output.state.vector;name=kind(v)
        if name and output.page=='DELEGATED':
            count=3 if name=='cleric' else 2
            if (v[1769] in (16,count) and [i for i in range(110,170) if output.supported_actions[i]]==list(range(110,110+count))
                and all(v[322+6*i:328+6*i]==(8,i,0,0,0,1) for i in range(count)) and not any(v[322+count*6:706])):
                self._current=replace(output,state=replace(output.state,vector=v[:1769]+(count,)+v[1770:]))
                return self._current
        if not (output.page=='EVENT_RESULT_UNVERIFIED' and self._event_pending and transition and not output.done):
            return output
        original,action,offer=transition
        if offer is None:
            return output
        v=offer.vector;name=kind(v);w=source.state.vector
        if name=='cleric' and offer.name=='The Cleric' and offer.physical==0 and action==81:
            hp,gold=min(v[1],v[0]+v[2974]),v[2]-v[2972]
        elif name=='goop' and offer.name=='World of Goop' and offer.physical==1 and action==82:
            hp,gold=v[0],v[2]-v[2981]
        else:
            return output
        require(self._source_id==source.frame_id and source is self._delegate._current and
                original.engine_steps+1==source.engine_steps==output.engine_steps,'Event source mismatch')
        if (w[:3]!=(hp,v[1],gold) or w[3:6]!=v[3:6] or w[6:10]!=(5,0,3,0)
                or w[10:26]!=v[10:26] or w[32:322]!=v[32:322] or w[706:1769]!=v[706:1769]
                or w[1770:2683]!=v[1770:2683] or w[2748:2968]!=v[2748:2968] or w[3114:]!=v[3114:]):
            return output
        public=list(v);public[:3]=w[:3];public[1769]=1
        public[322:706]=[8,0,0,0,0,1]+[0]*378
        public[2683:2748]=[2]+[0]*64;public[2968:3114]=[2,1]+[0]*144
        self._current=replace(output,state=replace(output.state,vector=tuple(public)),page='EVENT_RESULT',
                              supported_actions=tuple(i==110 for i in range(189)),policy_mask=None,
                              action_gaps=('event_result_full_mask_unverified',))
        return self._current

class ResourceEngine(ShiningEngine):
    setup_class=Resources

class EventSession(ShiningSession):
    def __init__(self,backing=None):
        if backing is not None and not isinstance(backing,ResourceEngine):
            raise TypeError('Expected the resource-event adapter')
        super().__init__(backing if backing is not None else ResourceEngine())

    @staticmethod
    def _view(f):
        f=ShiningSession._view(f)
        return replace(f,state=replace(f.state,state_version=f.state.state_version.removesuffix(SUFFIX)+'+public-paid-event-receipts-v1'+SUFFIX))
