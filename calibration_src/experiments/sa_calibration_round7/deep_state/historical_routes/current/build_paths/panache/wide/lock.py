"""Tie the signed candidate, parent, model adapter and independent evidence to one release record."""
from hashlib import sha256
import json
from pathlib import Path
from ....first import read,write
from . import edition
P=Path(__file__).resolve().parent
SOURCES=('compose.py','edition.py','geometry.py','gym_env.py','SCHEMA.json','../counter.py','../count.cpp',
         'verify.py','prefix.py','original_pair.py','fixture.py','controlled.cpp','training_test.py','../controlled_pair.cpp')
EVIDENCE=('MODEL.json','TRAINER.json','ORIGINAL_PAIR.json','PUBLIC_PREFIX.json','../COLLISION.json','../VANILLA.json.gz')
def run():
    model,training,native=(read(P/f) for f in EVIDENCE[:3])
    assert model['parent_signature']==edition.panache_parent.interface_signature().metadata()
    assert model['new_signature']==edition.interface_signature().metadata() and model['changed_coordinates']==[3445]
    assert training['optimizer_updates']==0 and all(t['other_width_rejected'] for t in training['tests'])
    assert native['differences']==0
    sources={f:sha256((P/f).read_bytes()).hexdigest() for f in SOURCES}
    evidence={f:sha256((P/f).read_bytes()).hexdigest() for f in EVIDENCE}
    binding=sha256(json.dumps([model['new_signature'],sources,evidence],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    write(P/'LOCK.json',dict(release_sha256=binding,parent=edition.panache_parent.__name__,entry=edition.__name__,
          source_sha256=sources,evidence_sha256=evidence,parent_signature=model['parent_signature'],
          signature=model['new_signature'],model_width=3446,actions=224,zero_based_index=3445,
          checked_natural_prefix=model['natural_prefix'],legacy_and_current_forward=training['tests'],
          original_steps=len(native['steps']),original_field_groups=native['tested'],original_differences=native['differences']))
    print('Signed candidate and evidence',binding,flush=True)
if __name__=='__main__':run()
