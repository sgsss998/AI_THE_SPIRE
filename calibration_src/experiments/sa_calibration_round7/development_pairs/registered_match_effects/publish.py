"""Seal module, paired original records, clone branches and exact original case paths in a relative manifest."""
from . import source,core_entry,edition
from ..registered_bandit_mask_loot import edition as parent

def run():
    h=source.HERE;c=source.campaign;sig=edition.interface_signature().state_sha256
    for n in ('COMPARISON','NATURAL','NEGATIVE','HELD_PAIRS','BRANCHES_3637','BRANCHES_4368'):
        assert c.read(h/(n+'.json'))['signature']==sig
    docs=('registered_bandit_mask_loot/FILES.json','registered_bandit_mask_loot/NATURAL.json.gz',
          'registered_library_effects/FILES.json','matching_inventory/PUBLIC_FILES.json','matching_inventory/ORIGINAL_METHODS.json',
          'matching_inventory/branches.py','registered_event_followups/capture.py')
    dependencies={name:c.sha(c.HERE/name) for name in core_entry.FILES}
    dependencies.update({str((h.parent/d).relative_to(c.HERE)):c.sha(h.parent/d) for d in docs})
    files={f.name:c.sha(f) for f in sorted(h.iterdir()) if f.is_file() and f.name!='FILES.json'}
    c.write(h/'FILES.json',dict(signature=sig,parent=parent.interface_signature().state_sha256,
      core=core_entry.interface_signature().state_sha256,wrap=core_entry.__name__+'.wrap',geometry=[3652,224],
      dependencies=dependencies,files=files))
    print(len(files),c.sha(h/'FILES.json'),sig,flush=True)
if __name__=='__main__':run()
