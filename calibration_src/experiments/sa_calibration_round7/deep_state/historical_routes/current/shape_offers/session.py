"""Keep an attack potion's four actual choices when an Act 3 shape is already dead."""
from dataclasses import replace
from .....combat_edges.residual.session import potion_offer
from .....death_family import session as battle
from ....shape_parties import session as shapes

def attach(owner):
    layer=owner
    while not isinstance(layer,battle.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise RuntimeError('Missing physical combat session')
    pages=layer.pages
    if pages._source is not None:raise RuntimeError('Install before the first decision')
    original=pages._publish
    def show(frame):
        prior=pages._source
        action=getattr(pages,'_last_action',None)
        result=original(frame)
        v=frame.state.vector
        if (prior is None or frame.done or action not in (70,71) or frame.page!='DELEGATED'
                or v[4:9]!=(3,20,9,1,5) or prior.state.vector[3:10]!=v[3:10] or any(v[17:22])
                or result.action_gaps!=('death_boundary_unknown',) or any(result.supported_actions)
                or prior.action_gaps or prior.policy_mask!=prior.supported_actions or not prior.supported_actions[action]
                or frame.action_gaps or frame.policy_mask!=frame.supported_actions):return result
        e=pages._backing;raw=e._raw
        if (pages._source is not frame or raw is not e._source._current or raw.raw_base[993:1253]!=v[993:1253]
                or raw.engine_steps!=frame.engine_steps or not potion_offer(prior,action,frame,raw,e._source._backend)):return result
        witness=battle.r3.ordinary.observer().inspect(e._source._env)
        checked=shapes.check(frame,witness)
        if not checked or checked[1] or witness['input']!=2 or witness['queue'] or witness['card_queue']:return result
        old=battle.r3.ordinary.rows(prior.state.vector);new=battle.r3.ordinary.rows(v)
        if [r[:10] for r in old]!=[r[:10] for r in new] or any(old[j][1] for j in checked[0]):return result
        values=list(result.state.vector)
        for j in checked[0]:
            i=993+52*j
            values[i+10:i+52]=prior.state.vector[i+10:i+52]
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),supported_actions=frame.supported_actions,
                               policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=show
    return owner
