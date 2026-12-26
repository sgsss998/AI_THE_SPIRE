"""A dead Chosen leaves the original remaining Byrd and its Flight stacks targetable."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...death_family import session as ordinary
from ...hand_edges.session import controls
from ...combat_edges.residual.session import potion_offer
from silent_env.interface import InterfaceMismatch

BYRD=ordinary.MONSTERS['BYRD']+1
CHOSEN=ordinary.MONSTERS['CHOSEN']+1
casualty=_local_dependencies(ordinary.casualties,COMPANIONS={'BYRD','CHOSEN'},VICTIMS={'CHOSEN'})

def attach(owner):
    layer=owner
    while not isinstance(layer,ordinary.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_chosen_casualty',False):raise InterfaceMismatch('Install before reset')
    previous=pages._publish
    def publish(f):
        last=pages._source;action=getattr(pages,'_last_action',None);result=previous(f);v=f.state.vector
        if (last is None or last.done or f.done or v[4:8]!=(2,20,9,1) or v[993]!=BYRD or v[1045]!=CHOSEN or v[1046]
            or v[3:6]!=last.state.vector[3:6] or pages._source is not f or f.page not in ('DELEGATED','SETUP_HAND')):return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        w=ordinary.r3.ordinary.observer().inspect(e._source._env)
        if casualty(f,w)!=([1],[]):return result
        if f.page=='SETUP_HAND':
            if w['input']!=2 or not controls(e,f,raw):return result
            gap=('setup_potion_controls_unverified',) if any(v[17:22]) else ()
        else:
            if f.action_gaps or f.policy_mask!=f.supported_actions:return result
            hand=w['input']==2 and raw.hand_order.active
            fixed=w['input']==1 and not w['queue']
            modal=w['input']==2 and not w['queue'] and potion_offer(last,action,f,raw,e._source._backend)
            if not (modal or (hand or fixed) and ordinary.checked_bindings(f,raw,e._source._env,{1},hand)):return result
            gap=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        out=list(result.state.vector)
        if last.state.vector[1045:1048]==v[1045:1048]:out[1055:1097]=[0]*42
        pages.phase=ordinary.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(out)),supported_actions=f.supported_actions,
                               policy_mask=None if gap else f.supported_actions,action_gaps=gap)
        return pages._current
    pages._publish=publish;pages._chosen_casualty=True
    return owner
