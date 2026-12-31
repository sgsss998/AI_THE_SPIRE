"""Use Entropic Brew in either purge picker phase and retain the selected physical card."""
from dataclasses import replace
from numbers import Integral
from experiments.public_shop.session import check
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from ...shop_range.followup import effects as fx,session as legacy
from ..registered_shop_frontiers import source

OP='brew_inside_merchant_purge'
PAGES=('SHOP_GRID','SHOP_GRID_CONFIRM')

def preview(engine,f):
    inner=engine._inner;env=engine._source._env;raw=engine._source._current
    if f.page not in PAGES or f.done or f.action_gaps!=(source.GAP,):return None
    v=inner._parent.state.vector
    if (raw is not inner._core._session._current or raw.engine_steps!=inner._parent.engine_steps or raw.engine_steps!=f.engine_steps or env.steps!=raw.engine_steps
            or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256') or v[5:10]!=(20,4,0,1,0)
            or v[16:19]!=(2,fx.BREW,0) or set(dict(fx.base.relics(v))) & fx.base.HEAL_MODS):return None
    task=raw.choice_metadata['selection']
    if not (task['out_of_combat_select_active'] and task['grid_task_enum']==4 and task['grid_pick_count']==1
            and task['grid_selected_count']==0 and raw.backend_mask[50] and env.is_valid(50)):return None
    if not any(b.policy_id==70 and b.simulator_id==50 and b.operation=='fixed' for b in raw.bindings):return None
    positions=inner._core._session.shop_grid
    if not positions or len(positions)!=len(set(positions)) or 173 not in inner._commands:return None
    rights=set(range(110,110+len(positions))) if f.page=='SHOP_GRID' else {172}
    if set(inner._commands)!=rights|{105,173}:return None
    if (f.page=='SHOP_GRID_CONFIRM')!=(inner._pending is not None):return None
    trial=env.clone();stream=fx.reader().streams(trial)[0]
    if not trial.step(50):return None
    if not fx.check_brew(v,tuple(trial.observe()),0,stream,fx.reader().streams(trial)[0]):return None
    after=tuple(trial.observe())
    if any(k not in fx.base.POTION_IDS or k in fx.base.OUTSIDE for k in after[17:19]):return None
    return tuple(positions),inner._pending,stream

def install(engine):
    if getattr(engine,'_r7_merchant_grid_brew',False):return engine
    engine._r7_merchant_grid_brew=True
    inner=engine._inner
    prior_grid,prior_step=inner._grid,inner.step
    def grid():
        f=prior_grid();proof=preview(engine,f)
        if proof is None:return f
        inner._commands[70]=(OP,proof)
        bits=tuple(i in inner._commands for i in range(len(f.supported_actions)))
        inner._current=replace(f,supported_actions=bits,policy_mask=bits,action_gaps=())
        return inner._current
    def step(action,*,frame_id,action_version):
        with inner._lock:
            cmd=inner._commands.get(action) if isinstance(action,Integral) and not isinstance(action,bool) else None
            if not isinstance(cmd,tuple) or cmd[0]!=OP:return prior_step(action,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if not f or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('The purge grid changed')
            check(action_version==POLICY_VERSION,'Unknown action coordinates')
            positions,pending,stream=cmd[1]
            src=inner._core._session;env=src._env;old=inner._parent
            check(f.page in PAGES and tuple(src.shop_grid)==positions and inner._pending==pending
                  and fx.reader().streams(env)[0]==stream,'The bottle or selected card changed')
            inner.delegate._provider.peek()
            next_frame=inner.delegate.step(action,frame_id=old.frame_id,action_version=old.action_version)
            inner._parent=next_frame
            check(next_frame.engine_steps==old.engine_steps+1 and fx.check_brew(old.state.vector,next_frame.state.vector,0,
                    stream,fx.reader().streams(env)[0]),'The drink changed cards, price, or random outcome')
            check(tuple(src.shop_grid)==positions and inner._pending==pending,'The drink detached the selected permanent card')
            engine._r7_brew_result=(src._current,tuple(next_frame.state.vector[17:19]),positions,pending)
            return inner._grid()
    inner._grid=grid;inner.step=step
    return engine

project=legacy.project
