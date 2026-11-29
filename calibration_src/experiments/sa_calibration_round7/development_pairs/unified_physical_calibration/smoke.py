"""Spawn both registered worker functions, a real fixed job and a development policy job in a private process."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from pickle import loads,dumps
import json
from ..combined_combat import fixed as old_fixed
from ...ordinary_pairs.reward_inventory.map_return.integration import edition as reference
from . import campaign,edition,worker

def run():
    for fn in (worker.worker,worker.fixed_play):assert loads(dumps(fn)) is fn
    files=campaign.files;source=old_fixed.parent.old.legacy.original
    known=source.read(source.PARENT/'regression/RESULT.json')['records']
    manifest=source.HERE/'regression'/reference.parent.interface_signature().state_sha256/'process-manifest.json'
    fixed_job=source.read(manifest)['jobs'][0]
    development=files.read(files.RUNS/'discovery-courier-200-v76/manifest.json')['jobs'][0]
    env=campaign.environment(edition.__name__);files.write(campaign.HERE/'ENVIRONMENT.json',env)
    with ProcessPoolExecutor(max_workers=1,mp_context=get_context('spawn')) as pool:
        idx,baseline=pool.submit(worker.fixed_play,(edition.__name__,known[0],fixed_job)).result()
        ix,blob=pool.submit(worker.worker,development,edition.__name__,2000).result()
    row=json.loads(blob)
    assert idx==ix==0 and baseline['repeat']['matched'] and row['determinism']['matched']
    assert campaign.receipt(row,development)==row['audited_process_sha256']
    files.write(campaign.HERE/'SPAWN.json',dict(signature=edition.interface_signature().metadata(),importable=[f.__module__+'.'+f.__name__ for f in (worker.worker,worker.fixed_play)],
        fixed=dict(seed=baseline['seed'],reason=baseline['reason'],repeat=baseline['repeat'],inputs=len(baseline['actions'])),
        development=dict(seed=row['seed'],reason=row['reason'],repeat=row['determinism'],inputs=len(row['actions']),receipt=row['audited_process_sha256'])))
if __name__=='__main__':run()
