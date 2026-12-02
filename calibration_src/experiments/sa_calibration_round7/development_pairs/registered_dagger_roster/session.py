"""Restrict the new five target coordinates to a fully observed Reptomancer battle with >7 bodies."""
from dataclasses import replace
from ...death_family import session as family
from ...deep_state.reptomancer_seven.edition import Signed, TAG as INNER_TAG
from ..registered_sentry_boundary.shared_cleanup import clear_dead_poison
from .roster import active,inspect,update

def install_engine(engine):
    src=engine._source
    if getattr(src,'_settled_snake_v2',False):return engine
    capture=src._capture
    advance=src.step
    eligible=False
    def wrapped_step(action,*,frame_id):
        nonlocal eligible
        with src._lock:
            previous=src._current
            eligible=(previous is not None and previous.frame_id==frame_id and
                      previous.raw_base[4:9]==(3,20,9,1,4) and
                      previous.raw_base[1097]==family.MONSTERS['REPTOMANCER']+1)
            try:return advance(action,frame_id=frame_id)
            finally:eligible=False
    def clean_capture():
        if eligible:
            w=family.r3.ordinary.observer().inspect(src._env)
            if (len(w.get('physical_order',()))>7 and w['input']==1 and w['undecided'] and
                not any(w[k] for k in ('over','queue','card_queue','end_queued','turn_ended'))):
                for i,m in enumerate(w['rows']):
                    poison=m['powers'].get('POISON',0)
                    if m['id']=='DAGGER' and not m['targetable'] and not m['hp'] and not m['block'] and poison:
                        if not clear_dead_poison(src._env,i,family.MONSTERS['DAGGER']+1,m['max'],poison):
                            raise ValueError('Retired dagger identity changed before poison settlement')
        return capture()
    src.step=wrapped_step;src._capture=clean_capture;src._settled_snake_v2=True
    return engine

def find_layer(owner):
    seen=set(); stack=[owner]
    while stack:
        x=stack.pop()
        if id(x) in seen:continue
        seen.add(id(x))
        if isinstance(x,Signed):return x
        stack.extend(c for k,c in vars(x).items() if k in ('owner','delegate','base','parent','session','inner','source','wrapped','_session','_owner','_base','_parent') and hasattr(c,'__dict__'))
    raise ValueError('Expected the original target-coordinate adapter')

def install(owner,engine):
    layer=find_layer(owner)
    pages=layer.pages
    if pages._source is not None:raise ValueError('Install before first reset')
    layer.roster=None
    old_show=pages._publish;old_project=layer._project
    def show(f):
        out=old_show(f)
        w=inspect(engine,f)
        if w is None:
            layer.roster=None
            return out
        layer.roster=update(layer.roster,engine,w,getattr(pages,'_last_action',None))
        if not active(layer.roster):return out
        if (f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions or
            any(w[k] for k in ('over','has_horn','has_specimen','card_queue','end_queued','turn_ended'))):return out
        raw=engine._raw; hand=w['input']==2 and raw.hand_order.active
        if not(hand or w['input']==1 and not w['queue']):return out
        dead={i for i,m in enumerate(w['rows']) if not m['targetable']}
        if not family.checked_bindings(f,raw,engine._source._env,dead,hand):return out
        gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        if set(out.action_gaps)-{'death_boundary_unknown','reptomancer_original_positions_unverified','additional_hand_replacement_unverified'}:return out
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
        return pages._current
    def project(f):
        if not active(layer.roster):return old_project(f)
        layer.original=f
        layer.reverse={i:i for i,val in enumerate(f.supported_actions) if val}
        v=list(f.state.vector)
        for i in range(5):
            j=993+i*52
            if v[j] and not v[j+1]:
                v[j+7:j+52]=[0]*45
                v[3168+i]=0
        v[1770]=5
        layer.public=replace(f,state=replace(f.state,vector=tuple(v),state_version=f.state.state_version+INNER_TAG),
            action_version=f.action_version+INNER_TAG)
        return layer.public
    pages._publish=show;layer._project=project
    return layer
