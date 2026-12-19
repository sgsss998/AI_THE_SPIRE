"""Keep Setup choices bound to the hand before the Automaton summons either orb."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ...death_family import session as family
from ...hand_edges.session import controls
from ..bronze_boss.session import opening

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat decision owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_bronze_setup',False):raise InterfaceMismatch('Install before reset')
    previous=pages._publish
    def publish(f):
        prior=pages._source;result=previous(f)
        if f.page!='SETUP_HAND' or prior is None or prior.state.vector[3:9]!=f.state.vector[3:9] or pages._source is not f:return result
        e=pages._backing
        if not opening(f,e):return result
        observation=family.r3.ordinary.observer().inspect(e._source._env);valid=controls(e,f,e._raw)
        if (observation['input']!=2 or not observation['undecided'] or observation['over'] or not valid
                or any(observation[k] for k in ('card_queue','end_queued','turn_ended'))):return result
        partial=any(f.state.vector[17:22]);pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,supported_actions=f.supported_actions,policy_mask=None if partial else f.supported_actions,
                               action_gaps=('setup_potion_controls_unverified',) if partial else ())
        return pages._current
    pages._publish=publish;pages._bronze_setup=True
    return owner
