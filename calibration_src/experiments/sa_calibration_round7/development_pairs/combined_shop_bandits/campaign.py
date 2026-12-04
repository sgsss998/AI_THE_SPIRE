from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_hand_and_sear import campaign as joint
from .worker import worker
DEFAULT=__package__+'.edition'
HERE=Path(__file__).resolve().parent
files=campaign=joint.files
receipt=joint.receipt
geometry=joint.geometry
process=joint.process
run_job=joint.run_job
LOCAL=('edition.py','core_entry.py','process_entry.py','map_entry.py','panache_entry.py','campaign.py','worker.py','verify.py','smoke.py','lock.py')
COMPONENTS=('combined_hand_and_sear/FILES.json','masked_bandits/PUBLISH.json','masked_bandits/loot/PUBLISH.json',
            'shop_discard/FILES.json','shop_discard/session.py','shop_discard/candidate.py','shop_discard/edition.py','shop_discard/verify.py',
            'shop_discard/COUNTEREXAMPLE.json','shop_discard/ORIGINAL_0.json','shop_discard/ORIGINAL_1.json')

def environment(name):
    if name!=DEFAULT:raise ValueError('Expected the registered shop and bandit candidate')
    result=bind(joint.environment,DEFAULT=DEFAULT)(name)
    for p in [*(HERE/f for f in LOCAL),*(HERE.parent/f for f in COMPONENTS)]:
        result['runner_sources'][str(p.relative_to(files.HERE))]=files.sha(p)
    for rel in ('masked_bandits/PUBLISH.json','masked_bandits/loot/PUBLISH.json'):
        manifest=files.read(HERE.parent/rel)
        for relative,digest in manifest.items():
            src=files.HERE.parents[1]/relative
            if files.sha(src)!=digest:raise ValueError('Modified closed bandit test source '+str(src))
            result['runner_sources'][str(src.relative_to(files.HERE))]=digest
    shop=HERE.parent/'shop_discard'
    for filename,digest in files.read(shop/'FILES.json')['files'].items():
        src=shop/filename
        if files.sha(src)!=digest:raise ValueError('Modified registered shop test source '+str(src))
        result['runner_sources'][str(src.relative_to(files.HERE))]=digest
    result['policy_revision']+=', physical dead bandit targets, original Red Mask event reward, shop full-belt discard'
    return result

def main():
    return bind(joint.prior.prior.original.batch.main,DEFAULT=DEFAULT,environment=environment,runner=SimpleNamespace(worker=worker))()
if __name__=='__main__':main()
