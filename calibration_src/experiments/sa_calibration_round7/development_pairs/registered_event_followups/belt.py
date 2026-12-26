"""Expose Big Fish's leave button after a verified Potion Belt pickup."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...event_box import session as box
from ...event_box.cursed_reward import inert
from ...event_results import session as event

# Pandora's Box applies its on-equip effect only when it is first obtained.
settled=bind(box.settled,HELD=box.HELD|inert|{box.relic_id('PANDORAS_BOX')},NEW={box.POTION_BELT})

def attach(engine):
    setup=engine._inner.delegate
    if getattr(setup,'_r7_fish_belt',False):return engine
    previous=setup._capture
    def capture(source):
        transition=setup._transition
        frame=previous(source)
        if not transition or not setup._event_pending or frame.done or frame.page!='EVENT_RESULT_UNVERIFIED':return frame
        before,action,offer=transition
        if offer is None or (offer.name,offer.physical,action)!=('Big Fish',2,83):return frame
        if not getattr(setup._delegate._session,'ordered_fish_bound',False):return frame
        event.require(source is setup._delegate._current and setup._source_id==source.frame_id and
                      source.engine_steps==before.engine_steps+1==frame.engine_steps,'Stale Big Fish result')
        vector=settled(offer.vector,source.state.vector)
        if vector is None or any(vector[17:22]):return frame
        setup._current=replace(frame,state=replace(frame.state,vector=vector),page='EVENT_RESULT',
                               policy_mask=event.LEAVE,supported_actions=event.LEAVE,action_gaps=())
        return setup._current
    setup._capture=capture;setup._r7_fish_belt=True
    return engine
