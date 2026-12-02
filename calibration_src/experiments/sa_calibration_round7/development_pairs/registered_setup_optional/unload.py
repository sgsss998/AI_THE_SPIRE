"""Ignore Curl Up's queued block when the original Unload hit has already killed its target."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_enemy_exits import session as base

UNLOAD=base.CARDS['UNLOAD']+1
targets=bind(base.candidates,CARDSPEC={UNLOAD:(14,18,1,False)})

def install(e):
    src=e._source
    if getattr(src,'_registered_unload_curl',False):return
    if src._current is not None:raise ValueError('Register Unload before starting the run')
    step=src.step;capture=src._capture;pending=None
    def advance(action,*,frame_id):
        nonlocal pending
        with src._lock:
            raw=src._current
            if raw is not None and raw.frame_id==frame_id:
                rows=targets(raw.raw_base,action)
                binding=next((b for b in raw.bindings if b.policy_id==action and b.operation=='fixed'),None) if rows else None
                if binding and raw.backend_mask[binding.simulator_id]:
                    trial=src._env.clone()
                    if trial.is_valid(binding.simulator_id) and trial.step(binding.simulator_id) and not trial.done:
                        board=base.battle.r3.ordinary.rows(tuple(trial.observe()))
                        dead=tuple(r for r in rows if board[r[0]][:4]==(r[1],0,r[2],r[4]) and not board[r[0]][6] and not board[r[0]][base.CURL])
                        if dead and base.editor().restore_curl_on_dead(trial,dead):pending=(raw.engine_steps+1,dead)
            try:return step(action,frame_id=frame_id)
            finally:pending=None
    def refresh():
        nonlocal pending
        if pending and src._env.steps==pending[0]:
            _,rows=pending;pending=None
            if not base.editor().restore_curl_on_dead(src._env,rows):raise RuntimeError('Target has changed since the clone')
        return capture()
    src.step=advance;src._capture=refresh;src._registered_unload_curl=True
