"""Model the paid purge, its non-refundable preview, and each event's distinct exit."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as local
from ..event_deck_selection import session as physical

BEGGAR='OLD_BEGGAR'
CLERIC='THE_CLERIC'
EVENTS={(physical.grid.EVENT[BEGGAR],0):(BEGGAR,4),(physical.grid.EVENT[CLERIC],1):(CLERIC,4)}
match=local(physical.origin,EVENTS=EVENTS)

def origin(e,f,a):
    found=match(e,f,a)
    if found and f.state.vector[2]>=75 and f.state.vector[4]==(2 if found[0]==BEGGAR else 1):
        return found

def payment(e,offer,base,label,old_flags):
    before,after=offer.state.vector,base.state.vector
    return (label in (BEGGAR,CLERIC) and before[2]>=75 and after[:3]==(*before[:2],before[2]-75)
            and before[3:6]==after[3:6] and before[10:26]==after[10:26]
            and before[32:112]==after[32:112] and before[706:898]==after[706:898])

def page(e,p,phase):
    if p.label==BEGGAR and phase=='GRID' and not getattr(p,'paid_continued',False):
        p.paid_continued=True;phase='PRAYER'
    e._paid_picker=p
    frame=physical.page(e,p,phase)
    if p.label==BEGGAR and phase in ('PRAYER','LEAVE'):
        v=list(frame.state.vector)
        if phase=='PRAYER':
            v[2968:3114]=[2,1,128,0,0,0,0,0,0,0,1]+[0]*135
        frame=replace(frame,page='PAID_BEGGAR_'+('CONTINUE' if phase=='PRAYER' else 'SETTLED'),state=replace(frame.state,vector=tuple(v)))
        e._current=frame
    return frame

install_picker=local(physical.install,origin=origin,page=page,payment=payment)

def install(e):
    if getattr(e,'_paid_event_positions',False):return e
    install_picker(e);previous=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            active=getattr(e,'_paid_picker',None)
            current=e._current
            legacy=None
            if (active is not None and active.label==CLERIC and active.phase=='PREVIEW' and a==172
                    and current is active.public and current.frame_id==frame_id and current.action_version==action_version
                    and e._raw is active.raw and e._source._current is active.raw):
                stack=e._inner.delegate
                legacy=stack._grid_origin
                physical.grid.require(legacy is not None and legacy.name=='The Cleric' and legacy.physical==1
                    and legacy.vector[:10]==active.offer.state.vector[:10] and not stack._event_pending,
                    'Original Cleric payment does not match the pending removal')
                stack._grid_origin=None
            try:
                shown=previous(a,frame_id=frame_id,action_version=action_version)
            except Exception:
                if legacy is not None and e._source._env.steps==active.raw.engine_steps:stack._grid_origin=legacy
                raise
            if shown.page=='PAID_BEGGAR_SETTLED':
                return previous(110,frame_id=shown.frame_id,action_version=shown.action_version)
            return shown
    e.step=advance;e._paid_event_positions=True;return e

def project(f,e):
    if origin(e,f,110)!=(BEGGAR,4):return f
    v=list(f.state.vector)
    v[2968:3114]=[2,0,130,0,75,0,0,0,0,0,1]+[0]*135
    return replace(f,state=replace(f.state,vector=tuple(v)))
