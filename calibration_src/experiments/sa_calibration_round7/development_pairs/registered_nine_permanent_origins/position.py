"""Restore the signed prefix and read exact object indices, including the three bottled-card references."""
from . import source
from ..registered_wheel_removal.source import current
from ..event_deck_selection.session import references
from ..following_combat.capture import replay,step
from ... import campaign as files
HERE=source.HERE

def load(index):
    p=HERE/f'POSITION_{index}.json'
    if not p.exists():
        start=HERE/f'CASE_{index}.json';c=files.read(start)
        e,s,f=replay(source.parent,c['job'],c['prefix'][:-1])
        def state(f):
            item=current(e,f);item['refs']=list(references(f,e).state.vector[3115:3118]);return item
        before=state(f);after=state(step(s,f,c['prefix'][-1]))
        assert before['master']==after['master']
        files.write(p,dict(job=c['job'],case_sha256=files.sha(start),before=before,after=after))
    return files.read(p)
if __name__=='__main__':
    import sys
    for index in map(int,sys.argv[1:]):
        a=load(index)['before'];print(index,a['refs'],a['belt'],flush=True)
