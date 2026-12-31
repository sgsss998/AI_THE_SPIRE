"""Seal both independent wrappers, retained inputs, native captures and natural routes."""
from . import source,edition,core_entry
from .descendants import edition as five,core_entry as final_core
def run():
    c=source.campaign;h=source.HERE
    s=edition.interface_signature().state_sha256;t=five.interface_signature().state_sha256
    for name in ('BRANCHES','PAIRED','PICKER_ONLY_NATURAL','NEGATIVE'):
        assert c.read(h/(name+'.json'))['signature']==s
    for name in ('descendants/BRANCHES','descendants/PAIRED','NATURAL'):
        assert c.read(h/(name+'.json'))['signature']==t
    assert c.sha(h/'ROUTE.json.gz')==c.read(h/'NATURAL.json')['archive']
    assert c.sha(h/'PICKER_ONLY_ROUTE.json.gz')==c.read(h/'PICKER_ONLY_NATURAL.json')['archive']
    deps={n:c.sha(c.HERE/n) for n in set(core_entry.FILES+final_core.FILES) if not n.startswith('development_pairs/registered_specimen_discard/')}
    doc=['registered_boss_threshold/UNRESOLVED_1034.json','registered_boss_threshold/INPUT_1034.json',
         'registered_boss_threshold/ROUTE_1034.json.gz','registered_boss_threshold/ThresholdPosition.java',
         'act_four_edits/rebirth/PickerClick.java','registered_boss_threshold/RETAIL_1034-native.json',
         'joint_death_cases/candidate.py','event_deck_selection/live.py','joint_death_cases/source.py',
         'registered_boss_threshold/core_entry.py']
    for rel in doc:deps[str((h.parent/rel).relative_to(c.HERE))]=c.sha(h.parent/rel)
    files={str(f.relative_to(h)):c.sha(f) for f in sorted(h.rglob('*')) if f.is_file() and f.name!='FILES.json' and not any(p.startswith('.') or p=='__pycache__' for p in f.relative_to(h).parts)}
    c.write(h/'FILES.json',dict(parent=source.previous.interface_signature().state_sha256,geometry=[3652,224],core_geometry=[3430,224],
        picker={'module':core_entry.__name__+'.wrap','core':core_entry.interface_signature().state_sha256,'complete':s},
        following={'module':final_core.__name__+'.wrap','core':final_core.interface_signature().state_sha256,'complete':t},
        files=files,dependencies=deps))
    print(len(files),len(deps),c.sha(h/'FILES.json'),s,t,flush=True)
if __name__=='__main__':run()
