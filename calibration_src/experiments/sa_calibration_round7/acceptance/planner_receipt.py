"""Compare independent public traces while auditing the kernel floor separately from displayed S."""
from hashlib import sha256
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import episode
from ..deep_state.natural import public_deep
from . import late_runner

def replay(seed,strategy,cap,runtime,checks):
    failures=[]
    source=SimpleNamespace(__name__=runtime.__name__,__file__=runtime.__file__,interface_signature=runtime.interface_signature,
        make_engine=runtime.make_engine,make_session=lambda e:late_runner.FailedAttempt(runtime.make_session(e),failures))
    if strategy in late_runner.LATE:
        route=late_runner.late_policy.game(seed,edition=source,cap=cap,verify=False,collect_keys=strategy=="act3_keys")
    elif strategy in public_deep.POLICIES:
        route=public_deep.game(seed,strategy,source,cap=cap,verify=False)
    else:
        raise ValueError("Expected a preassigned search strategy")
    inputs=list(route["actions"])
    if route["reason"].startswith("step_error/"):
        key=route["end"]["sha256"],route["reason"].removeprefix("step_error/")
        matches={a for state,detail,a in failures if (state,detail)==key}
        if len(matches)!=1:raise ValueError("The failing public step could not be reproduced")
        inputs.append(matches.pop())
    ordered=iter(inputs)
    def choose(frame,legal,rng,name,visits):
        aid=next(ordered)
        if aid not in legal:raise ValueError("Planned action disappeared on audit replay")
        return aid
    row,trace=_local_dependencies(episode._run,select=choose)(seed,strategy,cap,runtime,checks)
    if (row["actions"]!=route["actions"] or sha256(b"".join(trace[:-1])).hexdigest()!=route["trace"]
            or trace[-1].hex()!=route["end"]["sha256"] or next(ordered,None) is not None):
        raise ValueError("The replayed public positions or physical commands differ")
    public=int(route["end"]["floor"])
    native=row["engine_floor"]
    row["deep_search"]=dict(policy=strategy,starting_prefix=0,planner_end=route["reason"],
        public_floor=public,kernel_floor=native,matched_end_fingerprint=route["end"]["sha256"])
    if native!=public:
        difference=dict(kind="public_floor_differs_from_engine",expected=native,actual=public)
        row["semantic_counts"][difference["kind"]]=1
        finding=dict(step=len(row["actions"]),findings=[difference],after=route["end"])
        row["first_semantic"]=row["first_semantic"] or finding
        row["first_issue"]=row["first_issue"] or finding
    return row,trace
