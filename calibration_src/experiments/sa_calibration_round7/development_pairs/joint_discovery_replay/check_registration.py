"""Construct and validate both source manifests in temporary folders, including tampered registrations."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from . import campaign,cohorts,edition

def run():
    env=campaign.environment(campaign.DEFAULT)
    rows=[]
    for name,(count,want) in cohorts.SOURCES.items():
        with TemporaryDirectory() as temp:
            p=Path(temp);data=cohorts.manifest(p,count,2000,env,'development-replay',name)
            saved=campaign.files.read(p/'manifest.json'); assert data==saved
            cohorts.resume(saved,name,count,2000)
            failures=[]
            for field,edit in [
                ('strategy',lambda j:j.update(strategy='wrong')),
                ('seed',lambda j:j.update(seed=j['seed']+1)),
                ('rng',lambda j:j['process_rng']['initial_words'].__setitem__(0,j['process_rng']['initial_words'][0]+1)),
                ('pitch',lambda j:j['process_rng'].update(shop_pitch=not j['process_rng']['shop_pitch']))]:
                record=dict(saved,jobs=saved['jobs'][:]);record['jobs'][-1]=deepcopy(record['jobs'][-1])
                edit(record['jobs'][-1])
                try:cohorts.resume(record,name,count,2000)
                except ValueError:failures.append(field)
                else:raise AssertionError(field)
            rows.append(dict(name=name,count=count,source_sha256=want,first=saved['jobs'][0],last=saved['jobs'][-1],
                             rejected=failures,assignment=saved['process_master']))
    campaign.files.write(campaign.HERE/'REGISTRATION.json',dict(signature=edition.interface_signature().state_sha256,
                        development_only=True,dispatched_by_this_test=0,sources=rows))
    print([(r['name'],r['count']) for r in rows],flush=True)
if __name__=='__main__':run()
