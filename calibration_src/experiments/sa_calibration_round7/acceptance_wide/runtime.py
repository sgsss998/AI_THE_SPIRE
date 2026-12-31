"""Bind the tested wide model, its real decision-owning session and every admission source to one release."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..development_pairs.v78 import retail_names
from .. import campaign
from ..development_pairs.v77 import campaign as audited
from ..ordinary_pairs.reward_inventory.map_return.integration import geometry
from ..late_shops.courier.training import admission, campaign as process
from ..acceptance import gate

HERE=Path(__file__).resolve().parent
DEFAULT='experiments.sa_calibration_round7.complete_shop_return_and_city'
SOURCES=('runtime.py','gate.py','register.py','run.py','fixed.py','native.py','compatibility.py','gym_env.py','trainer.py','requirements.txt')
DEPENDENCIES=('acceptance/gate.py','seven_runner/gate.py','seven_runner/register.py','seven_runner/native.py',
 'native_evidence/gate.py','background_native/adjudicate.py','late_shops/courier/training/admission.py',
 'late_shops/courier/training/fixed_evidence.py','late_shops/courier/training/fixed704.py',
 'late_shops/courier/training/resume704.py','late_shops/courier/training/continued_caps.py',
 'development_pairs/native_events/oracles.py','development_pairs/v78/retail_names.py','deep_state/roster_offers/gate.py','development_pairs/v77/campaign.py')

audited_worker=bind(audited.worker,compare=retail_names)

def environment(name):
    module=import_module(name)
    with geometry.for_runtime(module):
        sig=module.interface_signature();shape=geometry.describe(sig)
        gate.require((shape.width,shape.actions)==(3445,224),'Expected the declared 3445/224 runtime')
    report=audited.environment(name)
    hashes=report['runner_sources']
    for path in [*(HERE/f for f in SOURCES),*(campaign.HERE/f for f in DEPENDENCIES)]:
        hashes[str(path.relative_to(campaign.HERE.resolve()))]=campaign.sha(path)
    root=campaign.HERE.parents[1]
    paths=('vendor/sts-lightspeed-toolkit/bindings/sts_rl/rewards.py','experiments/episode_outcomes193/rollout.py')
    report['trainer_project_inputs']={n:campaign.sha(root/n) for n in paths}
    report['native_project_inputs']={n:campaign.sha(root/n) for n in (
        'experiments/ordinary_reward_hooks193/audit.py','experiments/neow_rules_patch/verify.py',
        'experiments/reward_relic_scope/native_rules.py','native_runtime/compact_native_004/game/desktop-1.0.jar')}
    gate.require(report['native_project_inputs']['native_runtime/compact_native_004/game/desktop-1.0.jar']==retail_names.RETAIL,
                 'Unknown original game binary for power identities')
    return report

def receipt(row,job):
    admission.check_process(row,job)
    owners=row.get('created_sessions')
    gate.require(type(owners) is int and owners>=1,'Audited process owner was not recorded')
    payload=dict(index=job['index'],seed=job['seed'],strategy=job['strategy'],created_sessions=owners,
                 model=row['model_interface'],trace_sha256=row['trace_sha256'],process=row['process_rng'])
    return sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def worker(job,name,cap):
    index,data=audited_worker(job,name,cap)
    row=json.loads(data)
    row['audited_process_sha256']=receipt(row,job)
    return index,json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(',',':'))
