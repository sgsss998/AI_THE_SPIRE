from . import source,edition,core_entry
from ..registered_library_effects import edition as parent
def run():
    c=source.campaign;p=source.HERE;sig=edition.interface_signature().state_sha256
    check=c.read(p/'RESULTS.json');negative=c.read(p/'NEGATIVE.json')
    assert check['signature']==negative['signature']==sig and check['original_frames']==28 and len(check['branches'])==4
    assert c.sha(p/'NATURAL.json.gz')==check['natural']['route'] and check['natural']['repeat']['matched']
    dependencies={n:c.sha(c.HERE/n) for n in core_entry.FILES}
    for file in (p.parent/'registered_library_effects/FILES.json',p.parent/'registered_library_effects/RUN_3637.json.gz',
                 p.parent/'registered_library_effects/FOLLOWING.json',p.parent/'masked_bandits/loot/PUBLISH.json',
                 source.old.HERE/'inspector.cpp'):
        dependencies[str(file.relative_to(c.HERE))]=c.sha(file)
    files={f.name:c.sha(f) for f in sorted(p.iterdir()) if f.is_file() and f.name!='FILES.json'}
    c.write(p/'FILES.json',dict(signature=sig,core=core_entry.interface_signature().state_sha256,
        parent=parent.interface_signature().state_sha256,geometry=[3652,224],wrap=core_entry.__name__+'.wrap',files=files,dependencies=dependencies))
    print(len(files),c.sha(p/'FILES.json'),sig,flush=True)
if __name__=='__main__':run()
