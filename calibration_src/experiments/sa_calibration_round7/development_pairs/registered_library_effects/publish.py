"""Bind this Library release to its actual original snapshots and its registered gameplay parent."""
from . import edition,core_entry,source,session,original
from ..library_egg_belt import source as fixture
from ..unified_physical_calibration import edition as parent
def run():
    h=source.HERE;files=source.campaign
    r=files.read(h/'RESULTS.json');neg=files.read(h/'NEGATIVE.json')
    signature=edition.interface_signature().state_sha256
    assert r['signature']==neg['signature']==signature
    assert len(r['original_branches'])==5 and sum(row['states'] for row in r['original_branches'])==24
    assert len(r['physical_choices'])==100 and len(r['natural'])==4 and [g['reason'] for g in r['natural']]==['loss']*3+['unsupported']
    assert all(g['unchanged_prefix'] and not g['partial'] for g in r['natural'])
    assert r['natural'][-1]['cause']==['reward_page_semantics_unverified']
    paths=(fixture.HERE/'LibraryPosition.java',fixture.HERE/'peer.py',h.parent/'unified_physical_calibration/FILES.json',
           *(source.capture.HERE/f'CASE_{i}.json' for i in source.CASES))
    required={str(x.relative_to(files.HERE)):files.sha(x) for x in paths}
    for name in core_entry.FILES:
        required[name]=files.sha(files.HERE/name)
    local={p.name:files.sha(p) for p in sorted(h.iterdir()) if p.is_file() and p.name!='FILES.json'}
    doc=dict(signature=signature,core=core_entry.interface_signature().state_sha256,parent=parent.interface_signature().state_sha256,
             core_wrap=core_entry.__name__+'.wrap',edition=edition.__name__,geometry=[3652,224],files=local,dependencies=required)
    files.write(h/'FILES.json',doc);print(len(local),files.sha(h/'FILES.json'),signature,flush=True)
if __name__=='__main__':run()
