"""Produce separate immutable inventories of the running edition and completed original replay evidence."""
import hashlib
import json
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
RUNTIME=('core_entry.py','process_entry.py','map_entry.py','panache_entry.py','edition.py','cohorts.py',
         'worker.py','campaign.py','fixed.py','smoke.py','check_registration.py','registered_start.py',
         'gate.py','counterexamples.py','test_unified.py','publish.py','README.md','DEPENDENCIES.json','ENVIRONMENT.json',
         'INTERFACE.json','REGISTRATION.json','STARTED.json','PROOF_fourth.json','PROOF_second_boss.json',
         'PROOF_rebirth.json','PROOF_compatibility.json')
FAMILIES=('shop','inherited','casualties','incense','picker','mushroom_reward','city','astrolabe')
def read(name):
    return json.loads((HERE/name).read_bytes())
def publish(extra=False):
    signature=read('INTERFACE.json')['signature']
    members=RUNTIME
    if extra:
        members=(*members,'PUBLISH_RUNTIME.json',*(f'PROOF_{n}.json' for n in FAMILIES),
                 *(f'ORIGINAL_{i}.json' for i in (493,4939,804)),'DEEP_AUDIT.json')
    for n in members:
        if n.startswith('PROOF_'):
            assert read(n)['signature']==signature,n
    files={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in members}
    doc=dict(entry=__package__+'.edition',registered_entry=__package__+'.gate.open_registered',signature=signature,
             core=read('INTERFACE.json')['core'],physical_geometry=[3652,224],files=files)
    path=HERE/('FILES.json' if extra else 'PUBLISH_RUNTIME.json')
    if path.exists() and read(path.name)!=doc:
        raise ValueError('Use a separate inventory identifier for a later version')
    path.write_text(json.dumps(doc,indent=2)+'\n')
    print(path.name,len(files),hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':publish('--evidence' in sys.argv)
