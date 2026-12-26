"""Restore a queued discard while the Awakened One is waiting to regain its second health bar."""
from dataclasses import replace
from . import hand
from ...awakened import session as cultists
from ...awakened.retail import rebirth

def attach(owner):
    fight = cultists.fight
    node = owner
    while not isinstance(node, fight.r3.TransitionSession):
        node = next((vars(node)[k] for k in ('delegate','owner','base','_owner') if k in vars(node)),None)
        if node is None:
            raise RuntimeError('Missing physical combat session')
    pages = node.pages
    previous = pages._publish
    if pages._source is not None or getattr(pages, '_awakened_paused_hand',False):
        raise RuntimeError('Install once before the first decision')

    def publish(frame):
        before = pages._source
        result = previous(frame)
        v = frame.state.vector
        if (before is None or frame.done or frame.page!='DELEGATED' or before.state.vector[3:10]!=v[3:10]
                or v[4:9]!=(3,20,9,1,7) or not v[1097+5] or frame.action_gaps
                or frame.policy_mask!=frame.supported_actions or result.action_gaps!=('death_boundary_unknown',)
                or any(result.supported_actions)):
            return result
        engine = pages._backing
        raw = engine._raw
        if (raw is not engine._source._current or raw.engine_steps!=frame.engine_steps
                or raw.raw_base[993:1253]!=v[993:1253]):
            return result
        if any(v[17:22]):
            valid = hand.menu(frame,raw,engine._source._env)
        else:
            valid = cultists.grids.menu(engine,frame,raw)
        if not valid:
            return result
        witness = fight.r3.ordinary.observer().inspect(engine._source._env)
        if witness['input']!=2 or not 1<=witness['queue']<=3:
            return result
        # The physical roster and HP checks are identical to the public rebirth window.
        # Its original helper expects ordinary combat input. Validate the picker separately above.
        unavailable = rebirth.paused(frame,dict(witness,input=1,queue=0))
        if not unavailable:
            return result
        values = list(result.state.vector)
        for idx in unavailable-{2}:
            j = 993+52*idx
            if before.state.vector[j:j+3]==v[j:j+3]:
                values[j+10:j+52]=[0]*42
        pages.phase = fight.r3.phase.CLEAR
        pages._current = replace(result,state=replace(result.state,vector=tuple(values)),supported_actions=frame.supported_actions,
                                 policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish = publish
    pages._awakened_paused_hand = True
    return owner
