"""Compare the public floor to the independent run on every audited decision and every replay."""
from argparse import ArgumentParser
from functools import lru_cache
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import campaign,campaign_choices,episode
from ..oracles import hand_potions
from . import queue_runner,planner_receipt,runner,late_runner


@lru_cache(maxsize=8)
def checks(edition):
    if edition.interface_signature().state_version.endswith("-v43"):
        return hand_potions
    return queue_runner.checks(edition)


def play(seed,style,cap,module,audit):
    engine=None
    def make_engine():
        nonlocal engine
        engine=module.make_engine()
        return engine
    def audit_frame(frame):
        results=audit.audit_frame(frame)
        core=engine._source._env
        if frame.engine_steps!=core.steps:
            raise ValueError("S came from another engine step")
        if frame.state.vector[3]!=core.floor:
            results.append(dict(kind="public_floor_differs_from_engine",expected=core.floor,actual=frame.state.vector[3]))
        return results
    env=SimpleNamespace(__name__=module.__name__,__file__=module.__file__,make_engine=make_engine,
                        make_session=module.make_session,interface_signature=module.interface_signature)
    audited=SimpleNamespace(audit_frame=audit_frame,audit_transition=audit.audit_transition)
    trial=planner_receipt.replay if style in (*late_runner.LATE,*late_runner.deep_policy.public_deep.POLICIES) else campaign_choices.play
    return trial(seed,style,cap,env,audited)


normal_trial=_local_dependencies(episode.trial,_run=play,edition_checks=checks,STRATEGIES=(
    *episode.STRATEGIES,*late_runner.LATE,*late_runner.deep_policy.public_deep.POLICIES))
run_job=_local_dependencies(runner.worker,normal_trial=normal_trial)
def worker(job,edition,cap):
    return run_job(job,edition,cap)


def environment(edition):
    env=queue_runner.environment(edition)
    for name in ("acceptance/holdings_runner.py","acceptance/planner_receipt.py","oracles/hand_potions.py",
                 "selection_inventory/audit_costs.py","selection_inventory/queued_drinks/audit.py"):
        env["runner_sources"][name]=campaign.sha(campaign.HERE/name)
    return env

execute=_local_dependencies(campaign.execute,environment=environment,worker=worker)

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--edition",required=True)
    parser.add_argument("--count",type=int,required=True)
    parser.add_argument("--cap",type=int,default=2000)
    parser.add_argument("--workers",type=int,choices=range(1,17),default=3)
    parser.add_argument("--replay-cohort",default="discovery-r6")
    args=parser.parse_args();args.purpose="development-replay"
    if args.name==args.replay_cohort or not all(n.replace("-","").isalnum() for n in (args.name,args.replay_cohort)):
        parser.error("Expected distinct named development cohorts")
    execute(args)
