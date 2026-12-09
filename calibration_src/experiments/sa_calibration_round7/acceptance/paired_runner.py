"""Run the development cohorts on v44 onward with signed early-key and late-game policies."""
from argparse import ArgumentParser
from functools import lru_cache
from types import SimpleNamespace
from random import Random
from os.path import relpath
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import campaign,episode
from ..deep_state.endgame_search import early_keys,early_manifest
from ..oracles import card_potions,targeted_hand
from . import runner,late_runner,planner_receipt,holdings_runner

EARLY="early_burning_elite"
POLICIES=(*late_runner.LATE,EARLY)
router=SimpleNamespace(LATE=POLICIES,deep_policy=late_runner.deep_policy)


@lru_cache(maxsize=12)
def checks(edition):
    tag=edition.interface_signature().state_version.split("-")[-1]
    if tag in ("v44","v45"):return card_potions
    if tag=="v46":return targeted_hand
    return holdings_runner.checks(edition)


def early_game(seed,*,edition,cap,verify,collect_keys):
    return early_keys.game(seed,edition=edition,cap=cap,verify=verify)


def planned(seed,style,cap,module,audit):
    if style!=EARLY:return planner_receipt.replay(seed,style,cap,module,audit)
    runtime=SimpleNamespace(FailedAttempt=late_runner.FailedAttempt,LATE=(EARLY,),
                            late_policy=SimpleNamespace(game=early_game))
    return _local_dependencies(planner_receipt.replay,late_runner=runtime)(seed,style,cap,module,audit)


play=_local_dependencies(holdings_runner.play,late_runner=router,planner_receipt=SimpleNamespace(replay=planned))
trial=_local_dependencies(episode.trial,_run=play,edition_checks=checks,STRATEGIES=(
    *episode.STRATEGIES,*POLICIES,*late_runner.deep_policy.public_deep.POLICIES))
run_job=_local_dependencies(runner.worker,normal_trial=trial)


def worker(job,edition,cap):
    return run_job(job,edition,cap)


def environment(edition):
    env=holdings_runner.environment(edition)
    current=early_manifest.description()
    if current!=campaign.read(campaign.HERE/"deep_state/endgame_search/EARLY_POLICY_MANIFEST.json"):
        raise ValueError("Early key strategy differed from its signed source inventory")
    for path,digest in current["source_sha256"].items():
        env["runner_sources"][relpath(campaign.HERE.parents[1]/path,campaign.HERE)]=digest
    for file in ("acceptance/paired_runner.py","deep_state/endgame_search/early_manifest.py",
                 "oracles/card_potions.py","oracles/targeted_hand.py","selection_inventory/targeted_belt/audit.py",
                 "selection_inventory/card_potions/audit.py"):
        env["runner_sources"][file]=campaign.sha(campaign.HERE/file)
    env["policy_revision"]+=", early burning elite "+current["sha256"]
    return env


def assignments(count,native_positions=()):
    styles=late_runner.assignments(count,native_positions)
    slots=[i for i,s in enumerate(styles) if s in POLICIES]
    Random("preassigned early burning elite v1").shuffle(slots)
    for i in slots[::3]:styles[i]=EARLY
    return styles


mixed_manifest=_local_dependencies(runner.development_manifest,assignments=assignments)
def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name");cli.add_argument("--edition",required=True);cli.add_argument("--count",required=True,type=int)
    cli.add_argument("--cap",type=int,default=2000);cli.add_argument("--workers",type=int,choices=range(1,17),required=True)
    cli.add_argument("--replay-cohort",default="discovery-r6");cli.add_argument("--mixed",action="store_true")
    a=cli.parse_args()
    if a.name==a.replay_cohort or not all(n.replace("-","").isalnum() for n in (a.name,a.replay_cohort)) or min(a.count,a.cap)<1:
        cli.error("Expected distinct public cohort names and positive run size")
    a.purpose="development-replay"
    manifest=mixed_manifest if a.mixed else campaign.new_manifest
    _local_dependencies(campaign.execute,worker=worker,environment=environment,new_manifest=manifest)(a)


if __name__=="__main__":main()
