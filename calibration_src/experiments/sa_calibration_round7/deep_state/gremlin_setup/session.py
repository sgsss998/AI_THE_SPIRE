"""Allow the source-bound Setup card selector in a verified Gremlin Leader formation."""
from dataclasses import replace
from ...death_family import session as family
from ...hand_edges.session import controls
from ..gremlin_leader.session import inspect
from silent_env.interface import InterfaceMismatch

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        attrs=vars(layer)
        layer=next((attrs[k] for k in ('delegate','base','owner') if k in attrs),None)
        if layer is None:raise InterfaceMismatch('Expected the battle decision owner')
    pages=layer.pages
    if getattr(pages,'_gremlin_setup',False) or layer._frame is not None:raise InterfaceMismatch('Install before reset')
    previous=pages._publish
    def publish(frame):
        last=pages._source;result=previous(frame);v=frame.state.vector
        if (last is None or last.done or frame.done or frame.page!='SETUP_HAND' or last.page not in ('DELEGATED','SETUP_HAND')
                or last.state.vector[3:6]!=v[3:6] or pages._source is not frame):return result
        e=pages._backing;raw=e._raw
        w=inspect(e,frame)
        if not (w and w['input']==2 and w['undecided'] and w['in_battle'] and not w['over']
                and not any(w[k] for k in ('has_horn','has_specimen','end_queued','turn_ended','card_queue'))
                and controls(e,frame,raw)):return result
        full=not any(v[17:22]);pages.phase=family.r3.phase.CLEAR
        result=replace(result,supported_actions=frame.supported_actions,policy_mask=frame.supported_actions if full else None,
                       action_gaps=() if full else ('setup_potion_controls_unverified',))
        pages._current=result
        return result
    pages._publish=publish;pages._gremlin_setup=True
    return owner
