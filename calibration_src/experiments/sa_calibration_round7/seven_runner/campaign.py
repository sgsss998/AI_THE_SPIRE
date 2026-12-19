"""Audited development or separately registered holdout campaigns, with a width-authoritative public contract."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import campaign as original,episode as old
from ..acceptance import paired_runner as paired,runner as base,planner_receipt,holdings_runner
from ..background_native.adjudicate import validate_freeze
from . import episode,geometry,receipts

def checks(module):
    if not episode.wide(module):return paired.checks(module)
    if not hasattr(module,'checks'):raise ValueError('Wide candidate must provide a signed frame/transition validator')
    return module.checks
planner=bind(planner_receipt.replay,episode=episode.proxy)
def planned(seed,style,cap,module,audit):
    return bind(paired.planned,planner_receipt=SimpleNamespace(replay=planner))(seed,style,cap,module,audit)
play=bind(holdings_runner.play,late_runner=paired.router,planner_receipt=SimpleNamespace(replay=planned),campaign_choices=SimpleNamespace(play=episode.run))
trial=bind(old.trial,_run=receipts.instrument(play),edition_checks=checks,STRATEGIES=(*old.STRATEGIES,*paired.POLICIES,*paired.late_runner.deep_policy.public_deep.POLICIES))
def transcript_trial(seed,actions,cap,runtime):
    def transcript(seed,style,cap,module,checker):
        iterator=iter(actions)
        def select(frame,legal,rng,name,visits):
            a=next(iterator)
            if a not in legal:raise ValueError('Missing original physical input')
            return a
        row,trace=bind(episode.run,select=select)(seed,style,cap,module,checker)
        if row['actions']!=actions or next(iterator,None) is not None:raise ValueError('Original transcript length differs')
        return row,trace
    trial=bind(old.trial,_run=receipts.instrument(transcript),STRATEGIES=('native_transcript',),edition_checks=checks)
    return trial(seed,'native_transcript',cap=cap,runtime=runtime,verify_repeat=True)

def native_actions(folder,edition,sha):
    from . import native
    return bind(base.transcript_actions,adjudicate=SimpleNamespace(adjudicate=native.adjudicate))(folder,edition,sha)
run_job=bind(base.worker,normal_trial=trial,transcript_trial=transcript_trial,transcript_actions=native_actions)

def worker(job,edition,cap):
    module=import_module(edition)
    if not episode.wide(module):return paired.worker(job,edition,cap)
    with geometry.using(geometry.signature(module)):return run_job(job,edition,cap)

def environment(edition):
    description=paired.environment(edition)
    if not episode.wide(import_module(edition)):return description
    for folder,names in {'seven_runner':('campaign','episode','geometry','native','native_retail','gate','regression','receipts','native_menu','native_peer','collect','register','native_replay'),
                         'double_split':('session','audit','candidate','coordinates'),
                         'background_native':('adjudicate','hand_replay','after_boss','potion_identity'),
                         'selection_inventory/smoke_clock':('native',)}.items():
        for name in names:
            file=folder+'/'+name+'.py'
            description['runner_sources'][file]=original.sha(original.HERE/file)
    clock='selection_inventory/smoke_clock/ORIGINAL_CLOCK.json'
    description['runner_sources'][clock]=original.sha(original.HERE/clock)
    description['policy_revision']+=', signed physical target and control coordinates v1'
    return description

assignments=paired.assignments

def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('name');cli.add_argument('--edition',required=True);cli.add_argument('--count',required=True,type=int)
    cli.add_argument('--workers',type=int,choices=range(1,17),default=3);cli.add_argument('--cap',type=int,default=2000)
    cli.add_argument('--replay-cohort',default='discovery-r6');cli.add_argument('--mixed',action='store_true')
    cli.add_argument('--freeze',type=Path)
    a=cli.parse_args()
    if not all(n.replace('-','').isalnum() for n in (a.name,a.replay_cohort)) or min(a.count,a.cap)<1:cli.error('Invalid cohort, cap or count')
    if a.freeze:
        p=original.RUNS/a.name/'manifest.json'
        if a.count!=10000 or validate_freeze(a.freeze,p)!=a.edition or original.read(p)['freeze_sha256']!=original.sha(a.freeze):
            raise ValueError('Expected registered frozen 10000-game cohort')
        a.purpose='acceptance';a.replay_cohort=None
    else:
        if a.name==a.replay_cohort:cli.error('Choose a separate output cohort')
        a.purpose='development-replay'
    manifest=paired.mixed_manifest if a.mixed else original.new_manifest
    bind(original.execute,worker=worker,environment=environment,new_manifest=manifest)(a)
if __name__=='__main__':main()
