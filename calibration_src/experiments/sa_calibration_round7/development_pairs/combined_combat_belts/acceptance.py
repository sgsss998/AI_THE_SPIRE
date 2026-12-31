"""Preserve all original release gates and add both coupled inventory regressions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat import acceptance as prior
from . import campaign as runtime,native_compare as compare,evidence,fixed

base=prior.base
req=prior.req
suite_check=prior.suite_check
native_check=bind(prior.native_check,compare=compare)
episode=bind(prior.episode,runtime=runtime)
audit_proxy=SimpleNamespace(audited=SimpleNamespace(environment=runtime.environment),process=runtime.process,receipt=runtime.receipt)
development=bind(prior.development,runtime=audit_proxy)
def history_oracles(root,name,ref):
    checks=bind(prior.history_oracles,runtime=runtime,evidence=evidence)(root,name,ref)
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        checks['bowl_original_states']=evidence.reward_bowls(folder)['original_states']
        checks['liquid_original_grids']=len(evidence.belt(folder,False)['paired_cases'])
    return checks
preflight=bind(prior.preflight,runtime=runtime,development=development,fixed=fixed,history_oracles=history_oracles)
def training(*args):
    return bind(prior.parent.training,validate_plan=validate_plan,episode=episode,native_check=native_check)(*args)
evaluate=bind(base.evaluate,parse_suite=suite_check,preflight=preflight,training=training)
gate=SimpleNamespace(base=base,req=req,compare=compare,suite_check=suite_check,evaluate=evaluate)
jobs=bind(prior.jobs,runtime=runtime)
validate_plan=bind(prior.validate_plan,gate=gate,runtime=runtime)
seal=bind(prior.seal,runtime=runtime,gate=gate)
register=bind(prior.register,runtime=runtime,gate=gate,jobs=jobs,validate_plan=validate_plan)
registry=SimpleNamespace(validate_plan=validate_plan)
run=bind(prior.run,gate=gate,register=registry,runtime=runtime)
compare_new=bind(prior.compare_new,gate=gate,register=registry,runtime=runtime)
if __name__=='__main__':bind(prior.main,runtime=runtime,evaluate=evaluate,seal=seal,register=register,run=run,compare_new=compare_new)()
