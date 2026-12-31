"""Project the public, settled Shining Light response on the existing event source."""
from dataclasses import replace

from experiments.common_relic193.rules import card_id, relic_id
from experiments.event_result_frontiers193.session import ResourceEngine, ResourceSetup, ResourceSession
from experiments.policy_neow_cards.session import require
from experiments.shining_light193.session import EVENT

VERSION = '+shining-light-public-permanent-instance-result-v1'
CARDS = {card_id(name) for name in (
    'STRIKE_GREEN', 'DEFEND_GREEN', 'SURVIVOR', 'NEUTRALIZE', 'BANE', 'BOUNCING_FLASK',
    'CALCULATED_GAMBLE', 'CHOKE', 'CLOAK_AND_DAGGER', 'DEFLECT', 'DISTRACTION',
    'FLECHETTES', 'PREDATOR', 'QUICK_SLASH', 'SNEAKY_STRIKE', 'SUCKER_PUNCH')}
BANE = card_id('ASCENDERS_BANE')
RING = relic_id('RING_OF_THE_SNAKE')
LAMENT = relic_id('NEOWS_LAMENT')
ALLOWED_RELICS = {(RING,0), (relic_id('FUSION_HAMMER'),0), (relic_id('CURSED_KEY'),0)}
ALLOWED_RELICS.update((RING,0,LAMENT,counter) for counter in range(5))
OFFER_ROWS = (8,0,0,0,0,1,8,1,0,0,0,1) + (0,)*372
LEAVE_ROWS = (8,0,0,0,0,1) + (0,)*378
LEAVE = tuple(i==110 for i in range(189))


def eligible_slots(v):
    if (len(v)!=3118 or v[3] not in range(2,9) or v[4:10]!=(1,20,1,0,3,EVENT)
            or v[1]!=66 or not 20<v[0]<=66 or v[22] not in range(12,16) or v[23] not in (1,2)
            or v[2968:3114]!=(2,0,129,20,0,0,0,0,0,0,2)+(0,)*135
            or v[322:706]!=OFFER_ROWS or v[1769] not in (2,16)):
        return ()
    end=32+int(v[23])*2
    if tuple(v[32:end]) not in ALLOWED_RELICS or any(v[end:112]):
        return ()
    n=int(v[22]); deck_end=706+2*n
    if any(v[deck_end:898]):
        return ()
    slots=[]
    for i in range(n):
        face,up=v[706+2*i:708+2*i]
        if face==BANE and up==0:
            continue
        if face not in CARDS or up not in (0,1):
            return ()
        if up==0:
            slots.append(i)
    return tuple(slots) if len(slots)>=2 else ()


def changed_slots(before,after):
    eligible=eligible_slots(before)
    if not eligible or len(after)!=3118:
        return ()
    if (after[0]!=before[0]-before[2971] or after[1:6]!=before[1:6] or after[6:10]!=(5,0,3,0)
            or after[10:322]!=before[10:322] or after[706:898:2]!=before[706:898:2]
            or after[898:1769]!=before[898:1769] or after[1770:2683]!=before[1770:2683]
            or after[2748:2968]!=before[2748:2968] or after[3114:]!=before[3114:]):
        return ()
    slots=tuple(j for j in range(96) if before[707+2*j]!=after[707+2*j])
    if len(slots)!=2 or any(j not in eligible or after[707+2*j]!=1 for j in slots):
        return ()
    return slots


class ShiningResultMixin:
    def _capture(self,source):
        transition=self._transition
        out=super()._capture(source)
        v=out.state.vector
        if out.page=='DELEGATED' and eligible_slots(v):
            if tuple(i for i in range(110,170) if out.supported_actions[i])==(110,111):
                self._current=replace(out,state=replace(out.state,vector=v[:1769]+(2,)+v[1770:]))
                return self._current
        if out.page!='EVENT_RESULT_UNVERIFIED' or not self._event_pending or not transition or out.done:
            return out
        original,action,offer=transition
        if offer is None or (offer.name,offer.physical,action)!=('Shining Light',0,81):
            return out
        before=offer.vector; after=source.state.vector
        if not changed_slots(before,after):
            return out
        require(source is self._delegate._current and source.frame_id==self._source_id
                and original.engine_steps+1==source.engine_steps==out.engine_steps,
                'Shining Light settlement does not belong to the just-executed decision')
        public=list(before)
        public[0]=after[0]
        public[706:898]=after[706:898]
        public[322:706]=LEAVE_ROWS
        public[1769]=1
        public[2683:2748]=[2]+[0]*64
        public[2968:3114]=[2,1]+[0]*144
        self._current=replace(out,state=replace(out.state,vector=tuple(public)),page='EVENT_RESULT',
                              supported_actions=LEAVE,policy_mask=None,
                              action_gaps=('event_result_full_mask_unverified',))
        return self._current


class ShiningResultSetup(ShiningResultMixin,ResourceSetup):
    pass

class ShiningResultEngine(ResourceEngine):
    setup_class=ShiningResultSetup

class ShiningResultSession(ResourceSession):
    def _publish(self,frame):
        frame=super()._publish(frame)
        self._frame=replace(frame,state=replace(frame.state,state_version=frame.state.state_version+VERSION))
        return self._frame


def make_session():
    return ShiningResultSession(ShiningResultEngine())
