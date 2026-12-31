"""The survival policy confirms a chosen card when the original RETAIN page requests one."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..deep_state.reptomancer_runner import episode as previous

def select(frame,actions,rng,strategy,visits):
    v=frame.state.vector
    if (strategy=='survival' and v[6:8]==(9,1) and v[26:29]==(22,1,1)
            and 172 in actions and 179 in actions):
        return 172
    return previous.selection(frame,actions,rng,strategy,visits)

run=bind(previous.run,select=select)
