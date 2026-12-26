"""Click the actual emerald key first, confirm player ownership, then take the two relics in reverse order."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from . import original
from .source import HERE,files

def run(i):
    src=HERE/f'INPUT_{i}.json';d=files.read(src)
    assert d['burning'] and not d['before']['stats'][13]
    name,monster=original.ENCOUNTERS[d['enemies'][0]]
    choices=['green']+['relic:'+k for k in reversed(d['drops'])]+['ordinary','card','back']
    cfg=dict(d['before'],seed=str(d['job']['seed']),streams=d['streams'],pools=d['pools'],burning=True,
             encounter=name,monster=monster,enemy_count=len(d['enemies']),choices=choices)
    def setup(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    with TemporaryDirectory() as tmp:
        p=Path(tmp);java=p/'ReturnedPurse.java';java.write_text(original.java_text())
        peer=p/'peer.py';text=original.peer_text()
        text=original.replace(text,'            if frame==last or probe:continue',
             """            green=(root/'green-claimed').exists()
            if rows and not green:continue
            frame['actual_green_key']=green
            if frame==last or probe:continue""")
        peer.write_text(text)
        r=original.native.run(d['job']['seed'],f'elite-key-first-{i}',[java,HERE/'KeyState.java'],peer,setup)
        r.update(input=files.sha(src),fixture=files.sha(java),peer=files.sha(peer),branch='key')
    assert not r['rows'][0]['actual_green_key'] and all(x['actual_green_key'] for x in r['rows'][1:])
    files.write(HERE/f'ORIGINAL_{i}_key.json',r)
    print(i, [x.get('actual_green_key') for x in r['rows']],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):run(i)
