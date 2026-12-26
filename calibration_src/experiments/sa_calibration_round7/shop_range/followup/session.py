from dataclasses import replace
from numbers import Integral
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.public_shop.session import check,shop_rows
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from .. import session as base
from . import effects as fx

def install(engine):
    inner=engine._inner
    check(getattr(inner,'_r7_store_range',False) and inner._current is None,'Expected fresh checked shop')
    door,shelf,grid,old_step=inner._door,inner._shelf,inner._grid,inner.step
    source=inner._core._session
    reserved=None
    def render(f):
        nonlocal reserved
        raw=source._current;v=inner._parent.state.vector;cmd=inner._commands
        page=f.page;is_grid=page in ('SHOP_GRID','SHOP_GRID_CONFIRM')
        if (f.done or raw.engine_steps!=inner._parent.engine_steps or source._env.steps!=raw.engine_steps
            or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256') or set(f.action_gaps)-{base.GAP}
            or v[5]!=20 or v[8:10]!=(1,0) or not 0<v[16]<=5):return f
        if is_grid:
            if (v[6:8]!=(4,0) or v[26:29]!=(4,1,0) or not inner._core._session.shop_grid or reserved is None):return f
            rights=({110+i for i in range(len(source.shop_grid))} if page=='SHOP_GRID' else {172})|{173}
            cmd[173]=('r7_cancel_offer',0)
        else:
            if page not in ('SHOP_ROOM','SHOP_SCREEN') or v[6:8]!=(8,0):return f
            rights={178} if page=='SHOP_SCREEN' else {110,171}
        held=dict(base.relics(v))
        if page=='SHOP_SCREEN':
            physical={(b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='shop_internal_slot'}
            for j,(slot,row) in enumerate(shop_rows(v)):
                if not row[5]:continue
                a=110+j;rights.add(a)
                if a in cmd or row[0]!=2 or row[1] not in (fx.PRISM,fx.PAINT,fx.DREAM,fx.MEDICAL):continue
                if row[1] in held or set(held)&base.SPECIAL or len(held)>=40 or (slot,81+slot) not in physical:continue
                d=raw.choice_metadata['choices'][slot]
                if (not d['legal'] or not d['described'] or d['slot']!=slot or d['sim_action']!=81+slot
                    or d['source_ref']['container']!='displayed_shop_slots' or row[:4]!=(d['kind'],*d['parameters'][:3])):continue
                trial=source._env.clone();prior=fx.reader().streams(trial)[1]
                if trial.is_valid(81+slot) and trial.step(81+slot) and fx.extra_buy(v,tuple(trial.observe()),slot,prior,fx.reader().streams(trial)[1]):
                    cmd[a]=('r7_extra_stock',slot)
        for j,p in enumerate(v[17:17+int(v[16])]):
            if not p:continue
            if p not in base.POTION_IDS:return f
            rights.add(105+j)
            if is_grid and raw.backend_mask[75+j] and any((b.policy_id,b.simulator_id)==(105+j,75+j) for b in raw.bindings):
                cmd[105+j]=('r7_grid_drop',j)
            if p not in base.OUTSIDE:continue
            a,eid=70+j,50+5*j;rights.add(a)
            if a in cmd or p!=fx.BREW or is_grid or set(held)&base.HEAL_MODS:continue
            if not raw.backend_mask[eid] or not any((b.policy_id,b.simulator_id)==(a,eid) for b in raw.bindings):continue
            trial=source._env.clone();rng=fx.reader().streams(trial)[0]
            if trial.is_valid(eid) and trial.step(eid) and fx.check_brew(v,tuple(trial.observe()),j,rng,fx.reader().streams(trial)[0]):
                cmd[a]=('r7_brew',j)
        mask=tuple(i in cmd for i in range(len(f.supported_actions)));ok=set(cmd)==rights
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if ok else None,action_gaps=() if ok else (base.GAP,))
        return inner._current
    inner._door=lambda:render(door());inner._shelf=lambda:render(shelf());inner._grid=lambda:render(grid())
    def request(a,*,frame_id,action_version):
        nonlocal reserved
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            f=inner._current
            if not isinstance(op,tuple) or op[0] not in ('r7_cancel_offer','r7_grid_drop','r7_extra_stock','r7_brew'):
                if f is not None and f.frame_id==frame_id and f.page=='SHOP_SCREEN' and op==13 and base.relic_id('MAW_BANK') not in dict(base.relics(f.state.vector)):
                    reserved=source._env.clone()
                out=old_step(a,frame_id=frame_id,action_version=action_version)
                if out.page not in ('SHOP_GRID','SHOP_GRID_CONFIRM'):reserved=None
                return out
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Shop decision expired')
            check(action_version==POLICY_VERSION,'Invalid shop input version')
            inner.delegate._provider.peek();kind,j=op;v=inner._parent.state.vector
            if kind=='r7_cancel_offer':
                if inner._pending is not None:
                    inner._pending=None;return inner._grid()
                fx.reader().cancel_purge(source._env,reserved);reserved=None
                inner._core._current=_model_frame(source._capture());inner._parent=inner.delegate._capture(inner._core._current)
                w=inner._parent.state.vector
                check(w[:3]==f.state.vector[:3] and w[6]==8 and w[16:26]==v[16:26] and base.deck(w)==base.deck(v)
                    and base.row_at(w,13)[3]==inner._price,'Cancel did not refund the full service and restore stock')
                inner._pending=inner._price=None
                return inner._shelf()
            if kind=='r7_extra_stock':
                prev=fx.reader().streams(source._env)[1];post=inner._execute(j).state.vector
                check(fx.extra_buy(v,post,j,prev,fx.reader().streams(source._env)[1]),'Relic purchase changed another asset')
                return inner._shelf()
            old=inner._parent;inner._current=None
            initial=fx.reader().streams(source._env)[0] if kind=='r7_brew' else None
            inner._parent=inner.delegate.step(a,frame_id=old.frame_id,action_version=old.action_version)
            w=inner._parent.state.vector
            if kind=='r7_grid_drop':
                belt=list(v[17:22]);belt[j]=0
                check(w[:17]==v[:17] and list(w[17:22])==belt and w[22:112]==v[22:112] and w[322:898]==v[322:898],
                      'Discard changed a purge selection or the debit')
                return inner._grid()
            check(fx.check_brew(v,w,j,initial,fx.reader().streams(source._env)[0]),'Random potion identity, slot or stream disagrees')
            return inner._shelf() if f.page=='SHOP_SCREEN' else inner._door()
    inner.step=request
    return engine

def project(frame,engine):
    f=base.project(frame,engine)
    owner=engine._inner._current
    if (f.page in ('SHOP_GRID','SHOP_GRID_CONFIRM') and owner is not None and f.page==owner.page and owner.engine_steps==f.engine_steps
        and owner.policy_mask is not None and not set(f.action_gaps)-{base.GAP} and owner.supported_actions==f.supported_actions[:len(owner.supported_actions)]
        and not any(f.supported_actions[len(owner.supported_actions):])):
        f=replace(f,policy_mask=f.supported_actions,action_gaps=())
    v=f.state.vector
    if v[7]==0 and v[1697]==2 and v[1699]==0 and v[1772]==0 and fx.PRISM in dict(base.relics(v)):
        values=list(v);values[1699]=values[1772]=1
        return replace(f,state=replace(f.state,vector=tuple(values)))
    return f
