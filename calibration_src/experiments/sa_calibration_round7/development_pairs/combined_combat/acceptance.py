"""Use the full 3652 gate with combined versioned runner hashes and the physical original comparator."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import acceptance as parent
from . import campaign as runtime,fixed,native_compare as compare,evidence
base=parent.base
req=parent.req
suite_check=parent.suite_check
native_check=bind(parent.native_check,compare=compare)
episode=bind(parent.episode,runtime=runtime)
audit_proxy=SimpleNamespace(audited=SimpleNamespace(environment=runtime.environment),process=runtime.process,receipt=runtime.receipt)
development=bind(parent.development,runtime=audit_proxy)
def history_oracles(root,name,ref):
    result=parent.history_oracles(root,name,ref)
    req(name==runtime.DEFAULT,'Historical cases require the recorded combined edition')
    with TemporaryDirectory() as target:
        folder=Path(target)
        pair=evidence.roster(folder);evidence.bottles(folder)
        result['original_gremlin_reverse_commands']=len(pair['reverse_map'])
        result['original_fruit_frames']=base.read(folder/'FRUIT.json')['frames']
    return result
preflight=bind(parent.preflight,runtime=runtime,development=development,fixed=fixed,history_oracles=history_oracles)
def training(*args):
    return bind(parent.training,validate_plan=validate_plan,episode=episode,native_check=native_check)(*args)
evaluate=bind(base.evaluate,parse_suite=suite_check,preflight=preflight,training=training)
gate=SimpleNamespace(base=base,req=req,compare=compare,suite_check=suite_check,evaluate=evaluate)
jobs=bind(parent.jobs,runtime=runtime)
validate_plan=bind(parent.validate_plan,gate=gate,runtime=runtime)
seal=bind(parent.seal,runtime=runtime,gate=gate)
register=bind(parent.register,runtime=runtime,gate=gate,jobs=jobs,validate_plan=validate_plan)
registry=SimpleNamespace(validate_plan=validate_plan)
run=bind(parent.run,gate=gate,register=registry,runtime=runtime)
compare_new=bind(parent.compare_new,gate=gate,register=registry,runtime=runtime)
def main():
    a=ArgumentParser();a.add_argument('mode',choices=('prefreeze','train','seal','register','run','compare'))
    for k in ('suite','dossier','freeze','manifest','release','mapping','folder','output'):a.add_argument('--'+k,type=Path)
    a.add_argument('--workers',type=int,default=1);a.add_argument('--cap',type=int,default=2000);a.add_argument('--commit');n=a.parse_args()
    root=runtime.files.HERE.parents[1]
    needed={'prefreeze':'suite dossier','train':'suite dossier freeze manifest release','seal':'suite dossier release commit mapping freeze',
            'register':'suite freeze folder','run':'freeze manifest','compare':'folder freeze manifest'}
    if not all(getattr(n,k) for k in needed[n.mode].split()):a.error('Missing required inputs: '+needed[n.mode])
    if n.mode in ('prefreeze','train'):
        report=evaluate(root,n.suite,n.dossier,n.mode,n.freeze,n.manifest,n.release)
        text=json.dumps(report,indent=2,ensure_ascii=False)
        if n.output:n.output.write_text(text+'\n')
        print(text);raise SystemExit(base.dispatch(report,None,root))
    if n.mode=='seal':seal(root,n.suite,n.dossier,n.release,n.commit,n.mapping,n.freeze)
    elif n.mode=='register':register(root,n.suite,n.freeze,n.folder,n.cap)
    elif n.mode=='run':run(n.freeze,n.manifest,n.workers)
    else:print(compare_new(n.folder,n.freeze,n.manifest))

if __name__=="__main__":main()
