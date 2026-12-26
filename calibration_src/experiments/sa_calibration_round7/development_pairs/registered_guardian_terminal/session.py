"""Apply the original order of Guardian's two queued power changes on a lethal Twin Slam."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.observation import schema
from ...death_family.thief_rewards.observation.build import build

GUARDIAN = schema()['enums']['MonsterId']['THE_GUARDIAN'] + 1


@lru_cache
def kernel():
    with TemporaryDirectory() as folder:
        return build(folder, Path(__file__).with_name('settle.cpp'), '_r7_guardian_lethal_twin_slam')


def install(engine):
    if getattr(engine, '_guardian_terminal_registered', False):
        return engine
    src = engine._source
    prior_capture, prior_step = src._capture, engine.step
    pending = None

    def capture(*args, **kwargs):
        nonlocal pending
        if pending is not None and src._env.steps == pending[0] + 1:
            _, attack = pending
            pending = None
            kernel().settle(src._env, attack)
        return prior_capture(*args, **kwargs)

    def step(action, *, frame_id, action_version):
        nonlocal pending
        with engine._lock:
            frame = engine._current
            if (action == 170 and frame is not None and not frame.done and frame.supported_actions[170]
                    and frame.frame_id == frame_id and frame.action_version == action_version
                    and frame.state.vector[993] == GUARDIAN):
                attack = kernel().begin(src._env, frame.engine_steps)
                if attack is not None:
                    pending = (frame.engine_steps, attack)
            try:
                return prior_step(action, frame_id=frame_id, action_version=action_version)
            finally:
                pending = None

    src._capture, engine.step = capture, step
    engine._guardian_terminal_registered = True
    return engine


def project(frame, engine):
    return frame
