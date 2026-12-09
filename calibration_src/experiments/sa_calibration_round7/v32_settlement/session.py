"""Retain each retail-backed treasure choice and a Fairy's automatic event resurrection."""
from dataclasses import replace
import json
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.reward_ui_adapter.adapter import Unsupported
from ..event_results import session as event
from ..treasure_claims import session as chest
from ..grids.session import POTION

ORIGINAL=json.loads(Path(__file__).with_name('ORIGINAL.json').read_text())
COUNTER={event.relic_id(n):r['encoded_counter'] for n,r in ORIGINAL['drops'].items()}
FAIRY=POTION['FAIRY_POTION']+1
BARK=event.relic_id('SACRED_BARK')
NO_HEAL={event.relic_id('MARK_OF_THE_BLOOM'),event.relic_id('MAGIC_FLOWER')}

def checked_treasure(v,w,op,value,rng,end):
    if op!='relic':return chest.receipt(v,w,op,value,rng,end)
    j=int(v[23])
    if not 0<j<40 or value in dict(event.relics(v)) or value not in COUNTER:return False
    return (w[:6]==v[:6] and w[10:23]==v[10:23] and w[23]==j+1 and w[24:26]==v[24:26]
            and w[32:112]==v[32:32+2*j]+(value,COUNTER[value])+v[34+2*j:112]
            and event.deck(v)==event.deck(w) and rng==end)

class OriginalTreasure(chest.Treasure):
    __init__=_local_dependencies(chest.Treasure.__init__,PAYLOAD=COUNTER)
    _publish=_local_dependencies(chest.Treasure._publish,receipt=checked_treasure)
    step=_local_dependencies(chest.Treasure.step,receipt=checked_treasure)

def fairy_result(v,w,seed):
    if v[5:10]!=(20,1,0,3,event.IDS['Shining Light']+1) or not 1<=v[16]<=5 or not 0<v[0]<=v[2971]:return None
    held=dict(event.relics(v))
    if NO_HEAL.intersection(held):return None
    slot=next((j for j,x in enumerate(v[17:17+int(v[16])]) if x==FAIRY),None)
    if slot is None:return None
    expected_hp=max(1,int(v[1])*(60 if BARK in held else 30)//100)
    belt=list(v[17:22]);belt[slot]=0
    if w[:3]!=(expected_hp,*v[1:3]) or w[17:22]!=tuple(belt):return None
    # Verify the ordinary Shining Light settlement with its separately observed damage and potion effects factored out.
    # Its comparator also reproduces the original two physical upgrade targets and all unchanged inventory.
    joined=list(v);joined[0]=expected_hp+v[2971];joined[17:22]=belt
    return event.event_result('Shining Light',0,tuple(joined),w,seed)

class SettlementMixin:
    def _capture(self,source):
        previous=self._prior;trans=self._transition
        frame=super()._capture(source)
        if frame.page=='REWARD_UNVERIFIED' and self._reward is None and chest.opened(previous,source):
            try:self._reward=OriginalTreasure(self._provider,self._delegate)
            except Unsupported:return frame
            return super()._capture(source)
        if (frame.page!='EVENT_RESULT_UNVERIFIED' or frame.done or not self._event_pending or not trans
                or source is not self._delegate._current or source.frame_id!=self._source_id):return frame
        before,action,offer=trans
        if offer is None or (offer.name,offer.physical,action)!=('Shining Light',0,81) or before.engine_steps+1!=source.engine_steps:return frame
        out=fairy_result(offer.vector,source.state.vector,self._provider.backend._env.seed)
        if out is None:return frame
        gap=event.EMPTY_RESULT if not any(out[17:22]) else 'event_result_full_mask_unverified'
        self._current=replace(frame,state=replace(frame.state,vector=out),page='EVENT_RESULT',supported_actions=event.LEAVE,
                              policy_mask=None,action_gaps=(gap,))
        return self._current
