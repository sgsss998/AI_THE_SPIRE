"""Feed a preassigned natural-start search policy through the independent per-step audit."""
from hashlib import sha256
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import campaign_choices, campaign_stasis, episode
from ..deep_state.natural import public_deep


class TrackedSession:
    def __init__(self, session, attempted):
        self.delegate = session
        self.attempted = attempted

    def __getattr__(self, name):
        return getattr(self.delegate,name)

    def step(self, action, **kwargs):
        self.attempted.append(action)
        return self.delegate.step(action,**kwargs)


def play(seed, strategy, cap, runtime, checks):
    if strategy not in public_deep.POLICIES:
        return campaign_choices.play(seed,strategy,cap,runtime,checks)
    attempted = []
    source = SimpleNamespace(__name__=runtime.__name__,__file__=runtime.__file__,
                             make_engine=runtime.make_engine,interface_signature=runtime.interface_signature,
                             make_session=lambda engine: TrackedSession(runtime.make_session(engine),attempted))
    route = public_deep.game(seed,strategy,source,cap=cap,verify=False)
    expected = route["actions"]
    if attempted!=expected and not (route["reason"].startswith("step_error/") and attempted[:-1]==expected):
        raise RuntimeError("The planner's public actions and observed attempts disagree")
    actions = iter(attempted)
    def next_action(frame, legal, rng, name, visits):
        action = next(actions)
        if action not in legal:
            raise ValueError("A planned action no longer names a public choice")
        return action
    replay = _local_dependencies(episode._run,select=next_action)
    row, trace = replay(seed,strategy,cap,runtime,checks)
    # The route hashes the pre-action state, independent of the audit's final frame.
    if row["actions"]!=expected or sha256(b"".join(trace[:-1])).hexdigest()!=route["trace"]:
        raise ValueError("A freshly planned public game diverged on the audit replay")
    if (row["engine_floor"]!=route["end"]["floor"] or trace[-1].hex()!=route["end"]["sha256"]
            or next(actions,None) is not None):
        raise ValueError("Different final state or unconsumed inputs in a planned game")
    row["deep_search"] = dict(policy=strategy,starting_prefix=route["old_prefix"],
                              width=route["beam_width"],planner_end=route["reason"],search_calls=route["search_calls"])
    return row,trace


trial = _local_dependencies(episode.trial,_run=play,edition_checks=campaign_stasis.edition_checks,
                            STRATEGIES=(*episode.STRATEGIES,*public_deep.POLICIES))
