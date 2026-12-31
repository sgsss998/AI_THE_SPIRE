"""Preserve prior release gates and require the exact eleven old games and both confirmed hand-belt families."""
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat_belts import acceptance as prior
from . import campaign as runtime,native_compare as compare,evidence,fixed
base=prior.base
req=prior.req
suite_check=prior.suite_check
native_check=bind(prior.native_check,compare=compare)
episode=bind(prior.episode,runtime=runtime)
audit_proxy=SimpleNamespace(audited=SimpleNamespace(environment=runtime.environment),process=runtime.process,receipt=runtime.receipt)
development=bind(prior.development,runtime=audit_proxy)
def history_oracles(root,name,ref):
    parent=bind(prior.history_oracles,runtime=runtime,evidence=evidence)
    result=parent(root,name,ref)
    with TemporaryDirectory() as temp:
        folder=Path(temp);rows=evidence.fixed_eleven(folder);evidence.new_branches(folder)
        result['eleven_fixed_cases']=len(rows);result['retained_fixed_hand_menus']=sum(len(r['resolved']) for r in rows)
    return result
preflight=bind(prior.preflight,runtime=runtime,development=development,fixed=fixed,history_oracles=history_oracles)
def training(*args):
    return bind(prior.prior.parent.training,validate_plan=validate_plan,episode=episode,native_check=native_check)(*args)
evaluate=bind(base.evaluate,parse_suite=suite_check,preflight=preflight,training=training)
gate=SimpleNamespace(base=base,req=req,compare=compare,suite_check=suite_check,evaluate=evaluate)
jobs=bind(prior.jobs,runtime=runtime)
validate_plan=bind(prior.validate_plan,gate=gate,runtime=runtime)
seal=bind(prior.seal,runtime=runtime,gate=gate)
register=bind(prior.register,runtime=runtime,gate=gate,jobs=jobs,validate_plan=validate_plan)
registry=SimpleNamespace(validate_plan=validate_plan)
run=bind(prior.run,gate=gate,register=registry,runtime=runtime)
compare_new=bind(prior.compare_new,gate=gate,register=registry,runtime=runtime)
if __name__=='__main__':bind(prior.prior.main,runtime=runtime,evaluate=evaluate,seal=seal,register=register,run=run,compare_new=compare_new)()
