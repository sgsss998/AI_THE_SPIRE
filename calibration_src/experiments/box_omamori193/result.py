"""Publish a settled original CM Leave for two witnessed positive box outcomes."""
from dataclasses import replace
from experiments.common_relic193.rules import relic_id
from experiments.event_result_frontiers193.session import EMPTY_RESULT
from experiments.policy_neow_cards.session import require
from experiments.public_event_values.projection import IDS
from silent_env.observation import schema

REGRET=schema()['enums']['CardId']['REGRET']+1
RING=relic_id('RING_OF_THE_SNAKE')
OUTCOMES={(relic_id('SNECKO_SKULL'),0),(relic_id('OMAMORI'),3)}
ENTRY=(1,20,1,0,3,IDS['Big Fish']+1)

def public_result(v,w):
    if (v[4:10]!=ENTRY or w[3:6]!=v[3:6] or w[6:10]!=(5,0,3,0) or v[:3]!=w[:3]
            or v[23]!=1 or v[32:34]!=(RING,0) or any(v[34:112]) or w[23]!=2 or w[32:34]!=v[32:34]
            or w[34:36] not in OUTCOMES or any(w[36:112]) or v[2968:2970]!=(2,0)
            or v[2586] not in (0,2) or any(v[2587:2683]) or v[1761:1764]!=(2,v[23],v[22])
            or w[1761:1764]!=(2,w[23],w[22]) or v[1769] not in (3,16)
            or not 1<=v[22]<96 or w[22]!=v[22]+1 or v[16]!=2):
        return None
    expected_rows=sum(((8,i,0,0,0,1) for i in range(3)),())+(0,)*366
    if tuple(v[322:706])!=expected_rows:
        return None
    start=706+2*int(v[22])
    if any(v[start:898]) or w[706:898]!=v[706:start]+(REGRET,0)+(0,)*(896-start):
        return None
    # The extra card's ordinary misc value is zero. Preserve the prior group's public availability.
    # The future MAP, including its choices and pointers, stays hidden until the authenticated Leave.
    unchanged=((10,22),(24,32),(112,322),(898,1761),(1764,1769),(1770,2586),(2587,2683),
               (2748,2968),(3114,3118))
    if any(w[a:b]!=v[a:b] for a,b in unchanged):
        return None
    values=list(v)
    values[22:24]=w[22:24]
    values[32:112]=w[32:112]
    values[706:898]=w[706:898]
    values[1762:1764]=w[1762:1764]
    values[322:706]=[8,0,0,0,0,1]+[0]*378
    values[1769]=1
    values[2683:2748]=[2]+[0]*64
    values[2968:3114]=[2,1]+[0]*144
    return tuple(values)

class BoxResultMixin:
    def _capture(self,source):
        transition=self._transition
        out=super()._capture(source)
        if out.page!='EVENT_RESULT_UNVERIFIED' or not self._event_pending or not transition or out.done:
            return out
        before,action,offer=transition
        if (offer is None or offer.name!='Big Fish' or offer.physical!=2 or action!=83
                or not getattr(self._delegate._session,'ordered_fish_bound',False)):
            return out
        require(source is self._delegate._current and source.frame_id==self._source_id
                and source.engine_steps==out.engine_steps==before.engine_steps+1,
                'Replaced or unbound Big Fish event transaction')
        vector=public_result(offer.vector,source.state.vector)
        if vector is None:return out
        gap=EMPTY_RESULT if vector[16:22]==(2,0,0,0,0,0) else 'event_result_full_mask_unverified'
        self._current=replace(out,state=replace(out.state,vector=vector),page='EVENT_RESULT',policy_mask=None,
                              supported_actions=tuple(i==110 for i in range(189)),action_gaps=(gap,))
        return self._current
