"""A mandatory discard can remain as the sole queued action after drawing the cards."""
from dataclasses import replace
from . import session as old

def attach(owner):
    node=owner
    while not isinstance(node,old.fight.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:raise RuntimeError('Missing physical combat session')
    pages=node.pages;prior=pages._publish
    if pages._source is not None:raise RuntimeError('Install prior to reset')
    def render(frame):
        before=pages._source;r=prior(frame)
        v=frame.state.vector
        if (before is None or frame.done or v[4:9]!=(3,20,9,1,5) or any(v[17:22]) or before.state.vector[3:10]!=v[3:10]
            or not frame.policy_mask or frame.policy_mask!=frame.supported_actions or frame.action_gaps or any(r.supported_actions)
            or r.action_gaps!=('death_boundary_unknown',)):return r
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.raw_base[993:1253]!=v[993:1253] or raw.engine_steps!=frame.engine_steps or not old.menu(e,frame,raw):return r
        w=old.fight.r3.ordinary.observer().inspect(e._source._env)
        if (w['input']!=2 or w['queue']!=1 or not w['in_battle'] or not w['undecided'] or w['over']
            or any(w[k] for k in ('turn_ended','end_queued','card_queue','has_horn','has_specimen')) or not old.waiting(frame,w)):return r
        pages.phase=old.fight.r3.phase.CLEAR
        pages._current=replace(r,supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=render
    return owner
