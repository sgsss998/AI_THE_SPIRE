"""Resolve Match and Keep with an Omamori charge and passive physical inventory."""
from numbers import Integral
from experiments.common_relic193.rules import relic_id
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from ..combat_edges.campaign_stops import match_potions as pot
from ..match_board.observation import faces

original=pot.original
OMAMORI=relic_id("OMAMORI")
EXTRA={OMAMORI,relic_id("ORNAMENTAL_FAN")}
ELIGIBLE=pot.RELICS|EXTRA

def settled(before,after,chosen,prior,post,last,physical):
    offset=next((j+1 for j in range(32,32+2*int(prior[23]),2) if prior[j]==OMAMORI),None)
    card=physical[chosen*2]
    blocked=(before.first is not None and offset is not None and prior[offset]>1
        and schema()["native_card_types"].get(str(card-1))=="CURSE" and card==physical[2*before.first])
    if not blocked:
        return original.result_of_flip(before,after,chosen,prior,post,last)
    if (post[offset]!=prior[offset]-1 or prior[:6]!=post[:6] or prior[10:26]!=post[10:26] or prior[32:offset]!=post[32:offset]
            or prior[offset+1:322]!=post[offset+1:322] or prior[706:898]!=post[706:898]
            or prior[2586:2683]!=post[2586:2683]):
        raise InterfaceMismatch("An Omamori charge must prevent the curse and preserve the deck and wallet")
    if not last and (after.first is not None or after.card_ids[chosen]!=card or
            after.selectable!=tuple(i for i in before.selectable if i!=chosen) or
            any(c!=after.card_ids[i] for i,c in enumerate(before.card_ids) if i!=chosen)):
        raise InterfaceMismatch("The two matching curses must leave exactly their own board positions")


class MatchRelics:
    def _start_match(self,before,frame):
        result=super()._start_match(before,frame)
        if result is not frame or before is None or frame.page!="DELEGATED" or frame.done:
            return result
        raw=self._raw;v=frame.state.vector
        if (raw is not self._source._current or before.state.vector[6]!=5 or v[5:10]!=(20,1,0,3,original.EVENT)
                or raw.state.vector!=v or not 0<v[22]<96 or len(original.deck(v))!=v[22]):
            return frame
        held=set(v[32:32+2*int(v[23]):2])
        if not held&EXTRA or not held<=ELIGIBLE:return frame
        if {i for i,on in enumerate(frame.supported_actions) if on}!=set(pot.drinks(raw))|set(pot.checked.drops(raw)):
            return frame
        first=original.read_board(raw,5)
        if first.first is not None or any(first.card_ids) or first.selectable!=tuple(range(12)):
            return frame
        self._match_game=original.Match(raw,frame,original.INTRO,5,tuple(v[6:10]))
        return self._match_frame()

    def step(self,action,*,frame_id,action_version):
        with self._lock:
            m=getattr(self,"_match_game",None)
            if m and m.phase==original.PLAY and isinstance(action,Integral) and 110<=action<122 and OMAMORI in m.raw.state.vector[32:112:2]:
                physical=faces(self,self._current)
                def checked(before,after,chosen,prior,post,last):
                    return settled(before,after,chosen,prior,post,last,physical)
                flip=_local_dependencies(original.MatchMixin.step,result_of_flip=checked)
                return flip(self,action,frame_id=frame_id,action_version=action_version)
            return super().step(action,frame_id=frame_id,action_version=action_version)
