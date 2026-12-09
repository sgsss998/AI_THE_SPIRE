"""A Big Fish box can upgrade two distinct deck occurrences as it awards its relic."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...event_results import session as event
from .match import RELICS

UPGRADES={event.relic_id("WAR_PAINT"):"SKILL",event.relic_id("WHETSTONE"):"ATTACK"}
# This helper projects a verified event onto its pending Leave screen. Validate the
# acquisition, resources, shuffled occurrence IDs, and Curse before calling it.
project_checked=_local_dependencies(event.event_result,box=lambda before,after:True)


def result(before,after,seed):
    old=event.relics(before);new=event.relics(after)
    if not old or len(new)!=len(old)+1 or old!=new[:-1] or not set(dict(old))<=RELICS or new[-1][1]!=0:return None
    category=UPGRADES.get(new[-1][0])
    if not category or new[-1][0] in dict(old) or before[:3]!=after[:3]:return None
    deck=event.deck(before)
    if any(cid==event.MULTI_UPGRADE for cid,_ in deck):return None
    eligible=[i for i,(cid,up) in enumerate(deck) if not up and event.TYPES[str(cid-1)]==category]
    positions=set(event.upgraded_positions(seed,int(before[3]),eligible))
    expected=tuple((cid,up+int(i in positions)) for i,(cid,up) in enumerate(deck))+((event.REGRET,0),)
    if event.deck(after)!=expected:return None
    return project_checked("Big Fish",2,before,after,seed)


class UpgradingBox:
    def _capture(self,source):
        trans=self._transition;out=super()._capture(source)
        if not trans or not self._event_pending or out.done or out.page!="EVENT_RESULT_UNVERIFIED":return out
        prior,command,offer=trans
        if (offer is None or (offer.name,offer.physical,command)!=("Big Fish",2,83)
                or not getattr(self._delegate._session,"ordered_fish_bound",False)):return out
        if source is not self._delegate._current or source.frame_id!=self._source_id or not out.engine_steps==source.engine_steps==prior.engine_steps+1:
            raise InterfaceMismatch("Big Fish upgrade transaction changed")
        v=result(offer.vector,source.state.vector,self._delegate._session._env.seed)
        if v is None:return out
        gap=event.EMPTY_RESULT if not any(v[17:22]) else "event_result_full_mask_unverified"
        self._current=replace(out,state=replace(out.state,vector=v),page="EVENT_RESULT",policy_mask=None,supported_actions=event.LEAVE,action_gaps=(gap,))
        return self._current
