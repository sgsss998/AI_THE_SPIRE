"""Carry independently bound hand choices across a retained slime parent or a proven Curl Up death."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ...combat_edges import session as split
from ...combat_edges.last_stops.choices import session as choice
from ...combat_edges.residual import session as residual
from ...death_family import session as family

def hand_menu(e,f,raw,w):
    menu=getattr(e,'_remaining_menu',None)
    if (menu is None or menu.task not in ('NIGHTMARE','WARCRY') or menu.raw is not raw
            or menu.layout is None or choice.cards(e)!=menu.objects or w['input']!=2 or w['queue']!=1):
        return False
    info=raw.choice_metadata
    sel=info['selection']
    if info['packet_sha256']!=raw.packet_sha256 or sel['task_name']!=menu.task or not sel['combat_select_active'] or sel['multi_task']:
        return False
    remaining,selected=menu.layout.remaining,menu.layout.selected
    n=len(menu.objects[0]);values=f.state.vector
    if (not 2<=n<=10 or len(info['choices'])!=n or len(selected)>1 or set(remaining+selected)!=set(range(n))
            or tuple(menu.layout.ranks())!=values[2684:2684+n] or values[27:29]!=(1,len(selected))
            or {i for i,on in enumerate(raw.backend_mask) if on}!=set(range(81,81+n))):
        return False
    expected=set(range(110,110+len(remaining))) | ({172,179} if selected else set())
    if expected!={i for i,on in enumerate(f.supported_actions) if on}:return False
    for i,(card,row) in enumerate(zip(menu.objects[0],info['choices'],strict=True)):
        ref=row['source_ref']
        if (not e._source._env.is_valid(81+i) or (row['sim_action'],row['slot'],ref['container'],ref['public_slot'])!=(81+i,i,'bc.cards.hand',i)
                or row['card_identity']['observation_id']!=card[0] or values[1253+6*i]!=card[0]
                or values[1258+6*i]!=int(i in selected)):
            return False
    return True

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner','_owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('No physical casualty owner')
    pages=layer.pages
    if pages._source is not None or getattr(pages,'_r7_casualty_pickers',False):raise InterfaceMismatch('Attach once before reset')
    previous=pages._publish
    curl_receipt=None
    def publish(f):
        nonlocal curl_receipt
        before=pages._source;action=getattr(pages,'_last_action',None)
        out=previous(f);v=f.state.vector
        if (before is None or f.done or not isinstance(action,int) or v[5:8]!=(20,9,1) or before.state.vector[3:8]!=v[3:8]):
            curl_receipt=None
            return out
        menu_phase=f.page==choice.HAND_PAGE or before.page==choice.HAND_PAGE
        louse=(v[1770]==2 and v[993]==v[1045]==residual.LOUSE and any(v[i+1]==0 and v[i+3]>0 for i in (993,1045)))
        if not menu_phase and not louse:
            curl_receipt=None
            return out
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:
            curl_receipt=None
            return out
        w=family.r3.ordinary.observer().inspect(e._source._env)
        curl=residual.curled(before,f,action,w,curl_receipt) if louse else None
        curl_receipt=curl[1] if curl else None
        if curl and out is pages._current:
            j,_,amount=curl
            offset=993+52*j
            if out.state.vector[offset:offset+3]!=v[offset:offset+3]:return out
            values=list(out.state.vector)
            values[offset+3]=0
            values[offset+family.STATUS['CURL_UP']]=amount
            out=pages._current=replace(out,state=replace(out.state,vector=tuple(values)))
        if (not menu_phase or pages.phase!=family.r3.phase.UNKNOWN or f.action_gaps or f.policy_mask!=f.supported_actions
                or any(v[17:22])):return out
        if split.split_slots(w):
            found=split.casualties(f,w)
        elif curl:
            found=([curl[0]],[])
        else:return out
        if not found or len(found[0])!=1 or found[1]:return out
        if f.page==choice.HAND_PAGE:
            if not hand_menu(e,f,raw,w):return out
        elif not(f.page=='DELEGATED' and w['input']==1 and w['queue']==0
                 and family.checked_bindings(f,raw,e._source._env,set(found[0]),False)):return out
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,
                               policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._r7_casualty_pickers=True
    return owner
