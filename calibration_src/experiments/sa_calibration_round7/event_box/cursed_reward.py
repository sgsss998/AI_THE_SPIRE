"""Settle a box containing Du-Vu Doll against the number of physical curses in the final deck."""
from dataclasses import replace
from pathlib import Path
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import session as boxes

inert=set(json.loads(Path(__file__).with_name("HELD_RELICS.json").read_text())["held"].values())
settled=_local_dependencies(boxes.settled,HELD=boxes.HELD|inert,NEW={boxes.DOLL})


class DollMixin:
    def _capture(self,source):
        trans=self._transition
        f=super()._capture(source)
        if not trans or f.page!="EVENT_RESULT_UNVERIFIED" or not self._event_pending or f.done:
            return f
        before,eid,offer=trans
        if (offer is None or (offer.name,offer.physical,eid)!=("Big Fish",2,83)
                or not getattr(self._delegate._session,"ordered_fish_bound",False)):
            return f
        boxes.event.require(source is self._delegate._current and source.frame_id==self._source_id and
               before.engine_steps+1==f.engine_steps==source.engine_steps,"Stale Big Fish reward")
        vector=settled(offer.vector,source.state.vector)
        if vector is not None:
            gap=boxes.event.EMPTY_RESULT if not any(vector[17:22]) else "event_result_full_mask_unverified"
            self._current=replace(f,state=replace(f.state,vector=vector),page="EVENT_RESULT",
                                  policy_mask=None,supported_actions=boxes.event.LEAVE,action_gaps=(gap,))
        return self._current
