"""Keep settled original event pages open while their optional potion input is executed."""
from dataclasses import replace
from numbers import Integral
from uuid import uuid4
from experiments.public_event_values.projection import IDS
from experiments.policy_composed.current import OBSERVED_LEAVES
from silent_env.runtime import StaleFrameError
from silent_env.policy_actions import POLICY_VERSION
from experiments.public_shop.session import check
from ..shop_range import session as pot
from ..shop_range.followup import effects as fx

FAMILIES={IDS[name]+1 for name in OBSERVED_LEAVES}
GAPS={'native_event_leave_evidence_temporal_only','event_result_full_mask_unverified'}
def agrees(v,w):
    return (v[:6]==w[:6] and v[10:26]==w[10:26] and pot.relics(v)==pot.relics(w) and pot.deck(v)==pot.deck(w))

def install(engine):
    owner=engine._inner.delegate;core=owner._delegate;source=core._session
    old_capture,old_step=owner._capture,owner.step
    active={}
    def enrich(f):
        nonlocal active
        active={}
        v=f.state.vector;raw=source._current
        if (f.page!='EVENT_RESULT' or not set(f.action_gaps) or not set(f.action_gaps)<=GAPS or not owner._event_pending
            or v[5:9]!=(20,1,0,3) or v[9] not in FAMILIES or v[2968:2970]!=(2,1) or v[1769]!=1
            or v[322:706]!=(8,0,0,0,0,1)+(0,)*378 or f.engine_steps!=raw.engine_steps or not 1<=v[16]<=5
            or not f.supported_actions[110] or raw.raw_base[6:10]!=(5,0,3,0) or not agrees(v,raw.raw_base)):return f
        known={110};rights={110};held=dict(pot.relics(v))
        for slot,item in enumerate(v[17:17+int(v[16])]):
            if not item:continue
            if item not in pot.POTION_IDS:return f
            aid,eid=105+slot,75+slot;rights.add(aid)
            if raw.backend_mask[eid] and any((b.policy_id,b.simulator_id)==(aid,eid) for b in raw.bindings):
                active[aid]=(eid,'discard',slot);known.add(aid)
            if item not in pot.OUTSIDE:continue
            aid,eid=70+slot,50+5*slot;rights.add(aid)
            if (set(held)&pot.HEAL_MODS or not raw.backend_mask[eid] or
                not any((b.policy_id,b.simulator_id)==(aid,eid) for b in raw.bindings)):continue
            trial=source._env.clone();before=raw.raw_base
            if item==fx.BREW:
                start=fx.reader().streams(trial)[0]
                ok=trial.step(eid) and fx.check_brew(before,tuple(trial.observe()),slot,start,fx.reader().streams(trial)[0])
            else:ok=trial.step(eid) and pot.drank(before,tuple(trial.observe()),slot)
            if ok:active[aid]=(eid,'brew' if item==fx.BREW else 'drink',slot);known.add(aid)
        mask=tuple(i in known for i in range(len(f.supported_actions)));complete=known==rights
        owner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return owner._current
    owner._capture=lambda packet:enrich(old_capture(packet))
    def request(a,*,frame_id,action_version):
        with owner._lock:
            f=owner._current
            op=active.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if f is None or f.page!='EVENT_RESULT' or op is None:
                return old_step(a,frame_id=frame_id,action_version=action_version)
            if f.frame_id!=frame_id or not owner._event_pending or core._current.frame_id!=owner._source_id:
                raise StaleFrameError('Settled event has been left')
            check(action_version==POLICY_VERSION,'Unexpected belt action version')
            owner._provider.peek();src=source._current;before=src.raw_base;eid,kind,slot=op
            core_frame=core._current;initial=fx.reader().streams(source._env)[0] if kind=='brew' else None
            current=core.step(a,frame_id=core_frame.frame_id,action_version=core_frame.action_version)
            raw=source._current;w=raw.raw_base
            if kind=='discard':
                expected=list(before);expected[17+slot]=0
                check(w==tuple(expected),'Discard changed an extra physical game field')
            elif kind=='brew':check(fx.check_brew(before,w,slot,initial,fx.reader().streams(source._env)[0]),'Refilled the wrong bottles')
            else:check(pot.drank(before,w,slot),'Potion changed unexpected resources')
            check(raw.engine_steps==src.engine_steps+1 and raw.raw_base[6:10]==(5,0,3,0),'New event outcome after a potion')
            owner._transition=(src,eid,None)
            try:fresh=old_capture(current)
            finally:owner._transition=None
            owner._event_pending=True
            vals=list(f.state.vector)
            vals[:3]=w[:3];vals[16:22]=w[16:22]
            pending=replace(f,frame_id=str(uuid4()),engine_steps=fresh.engine_steps,state=replace(f.state,vector=tuple(vals)),
                           action_gaps=('event_result_full_mask_unverified',))
            owner._current=pending
            return enrich(pending)
    owner.step=request
    return engine

def project(f,engine):
    if f.page!='EVENT_RESULT':return f
    owner=engine._inner.delegate._current
    if (owner is not None and owner.page==f.page and not set(f.action_gaps)-GAPS and owner.engine_steps==f.engine_steps
        and owner.policy_mask is not None and not owner.action_gaps and owner.supported_actions==f.supported_actions[:len(owner.supported_actions)]
        and not any(f.supported_actions[len(owner.supported_actions):])):
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
