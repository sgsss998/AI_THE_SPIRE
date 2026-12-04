"""Preassign late-game policies, then independently replay and audit their public actions."""
from hashlib import sha256
from os.path import relpath
from random import Random
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import campaign, episode
from ..deep_state.endgame_search import late_policy, manifest
from . import deep_policy, runner

LATE = ("boss_relic_and_poison", "act3_keys")


class FailedAttempt:
    def __init__(self, session, failures):
        self.session = session
        self.failures = failures
        self.frame = None

    def __getattr__(self, name):
        return getattr(self.session, name)

    def reset(self, *args, **kwargs):
        self.frame = self.session.reset(*args, **kwargs)
        return self.frame

    def step(self, action, **kwargs):
        try:
            self.frame = self.session.step(action, **kwargs)
        except (AssertionError, ValueError, RuntimeError, IndexError, KeyError) as exc:
            self.failures.append((episode.fingerprint(self.frame).hex(), str(exc), action))
            raise
        return self.frame


def play(seed, strategy, cap, runtime, checks):
    if strategy not in LATE:
        return deep_policy.play(seed, strategy, cap, runtime, checks)
    failures = []
    source = SimpleNamespace(__name__=runtime.__name__, __file__=runtime.__file__,
        interface_signature=runtime.interface_signature, make_engine=runtime.make_engine,
        make_session=lambda e: FailedAttempt(runtime.make_session(e), failures))
    route = late_policy.game(seed, edition=source, cap=cap, verify=False, collect_keys=strategy=="act3_keys")
    attempted = list(route["actions"])
    if route["reason"].startswith("step_error/"):
        issue = route["end"]["sha256"], route["reason"].removeprefix("step_error/")
        matches = {action for state, detail, action in failures if (state, detail)==issue}
        if len(matches)!=1:
            raise ValueError("Cannot bind the failed late-game action to the recorded final position")
        attempted.append(matches.pop())
    schedule = iter(attempted)
    def choose(frame, legal, rng, name, visits):
        action = next(schedule)
        if action not in legal:
            raise ValueError("The planned physical action is absent on independent replay")
        return action
    row, trace = _local_dependencies(episode._run, select=choose)(seed, strategy, cap, runtime, checks)
    if (row["actions"]!=route["actions"] or sha256(b"".join(trace[:-1])).hexdigest()!=route["trace"]
            or trace[-1].hex()!=route["end"]["sha256"] or row["engine_floor"]!=route["end"]["floor"]
            or next(schedule,None) is not None):
        raise ValueError("The uninterrupted audited game differs from the planned public route")
    row["deep_search"] = dict(policy=strategy, starting_prefix=0, planner_end=route["reason"],
        boss_variants=route["boss_plan_variants"], verified_candidates=route["physically_playable_wins"])
    return row, trace


trial = _local_dependencies(episode.trial, _run=play, edition_checks=runner.checks,
    STRATEGIES=(*episode.STRATEGIES,*deep_policy.public_deep.POLICIES,*LATE))
run_job = _local_dependencies(runner.worker, normal_trial=trial)


def worker(job,edition,cap):
    return run_job(job,edition,cap)


def environment(edition):
    env = runner.environment(edition)
    current = manifest.describe()
    if current != campaign.read(campaign.HERE/"deep_state/endgame_search/POLICY_MANIFEST.json"):
        raise ValueError("The late-game policy differs from its signed source inventory")
    for path,digest in current["source_sha256"].items():
        name=relpath(campaign.HERE.parents[1]/path, campaign.HERE)
        env["runner_sources"][name]=digest
    for file in ("acceptance/late_runner.py","deep_state/endgame_search/manifest.py","deep_state/endgame_search/POLICY_MANIFEST.json"):
        env["runner_sources"][file]=campaign.sha(campaign.HERE/file)
    env["policy_revision"]+=", preassigned A20 late-game plans "+current["sha256"]
    return env


def assignments(count, native_positions=()):
    original=runner.assignments(count,native_positions)
    slots=[i for i,style in enumerate(original) if style in ("attacks","supplies")]
    styles=("supplies","attacks",*LATE)
    expanded=[styles[i%4] for i in range(len(slots))]
    Random("R7 late-game mix, first revision").shuffle(expanded)
    for slot,style in zip(slots,expanded,strict=True):
        original[slot]=style
    return original


development_manifest=_local_dependencies(runner.development_manifest, assignments=assignments)
execute=_local_dependencies(campaign.execute, environment=environment, worker=worker, new_manifest=development_manifest)
main=_local_dependencies(runner.main, execute=execute)

if __name__=="__main__":
    main()
