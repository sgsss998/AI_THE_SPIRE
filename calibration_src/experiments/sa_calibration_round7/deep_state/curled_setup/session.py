"""Carry a witnessed Curl Up death across the Setup card picker and its confirmation."""
from dataclasses import replace
from ...combat_edges.last_stops import session as deaths
from ...hand_edges.session import controls
from silent_env.interface import InterfaceMismatch

def attach(owner):
    node=owner
    while not isinstance(node,deaths.base.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner') if k in vars(node)),None)
        if node is None:raise InterfaceMismatch('Missing combat settlement owner')
    pages=node.pages
    if node._frame is not None or getattr(pages,'_curl_setup',False):raise InterfaceMismatch('Install before reset')
    previous=pages._publish;records={};opened=False
    def publish(frame):
        nonlocal records,opened
        before=pages._source;aid=getattr(pages,'_last_action',None);result=previous(frame);v=frame.state.vector
        if (before is None or before.done or frame.done or v[5:8]!=(20,9,1)
                or before.state.vector[3:8]!=v[3:8] or frame.page not in ('DELEGATED','SETUP_HAND')
                or before.page not in ('DELEGATED','SETUP_HAND') or pages._source is not frame):
            records={};opened=False
            return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        if not any(v[i] in (deaths.base.MONSTERS['GREEN_LOUSE']+1,deaths.base.MONSTERS['RED_LOUSE']+1)
                   and v[i+1]==0 and v[i+3]>0 for i in range(993,1253,52)):return result
        w=deaths.base.r3.ordinary.observer().inspect(e._source._env)
        if any(w[k] for k in ('has_specimen','has_horn','card_queue')):return result
        records=deaths.receipts(before.state.vector,v,aid,w,records)
        if not records or not (opened or frame.page=='SETUP_HAND'):return result
        bound=deaths.checked(frame,w,records,raw)
        if not bound:return result
        (dead,escaped),proofs=bound
        if escaped or not dead or any('curl' not in proofs[j][0] for j in dead):return result
        if frame.page=='SETUP_HAND':
            if w['input']!=2 or not controls(e,frame,raw):return result
            opened=True
            gaps=('setup_potion_controls_unverified',) if any(v[17:22]) else ()
        else:
            if frame.action_gaps or frame.policy_mask!=frame.supported_actions:return result
            hand=w['input']==2 and raw.hand_order.active
            if not (hand or w['input']==1 and not w['queue']) or not deaths.base.checked_bindings(frame,raw,e._source._env,set(dead),hand):return result
            gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        out=list(result.state.vector)
        for j in dead:
            i=993+52*j;out[i+3]=0
            if before.state.vector[i+1]==0 and proofs[j][1]!=v[902]:out[i+10:i+52]=[0]*42
        pages.phase=deaths.base.r3.phase.CLEAR
        result=replace(result,state=replace(result.state,vector=tuple(out)),supported_actions=frame.supported_actions,
                       policy_mask=None if gaps else frame.supported_actions,action_gaps=gaps)
        pages._current=result
        return result
    pages._publish=publish;pages._curl_setup=True
    return owner
