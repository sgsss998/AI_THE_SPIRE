"""Recover the first new Duplicator encountered after the registered bottled Astrolabe."""
import gzip,json
from . import source,astro_edition as edition
from .position import current,references
from ..following_combat.capture import replay,step
def run():
    i=9734;f=source.HERE/'replays'/edition.interface_signature().state_sha256/f'ROUTE_{i}.json.gz'
    q=json.loads(gzip.decompress(f.read_bytes()));c=source.files.read(source.HERE/f'CASE_{i}.json');p=q['first_partial'];assert p['before']['event']=='DUPLICATOR' and p['after']['gaps']==[source.GAP]
    moves=q['actions'][:p['step']];e,s,offer=replay(edition,c['job'],moves[:-1])
    def props(frame):
        z=current(e,frame);z['refs']=list(references(frame,e).state.vector[3115:3118]);return z
    b=props(offer);n=props(step(s,offer,moves[-1]))
    r=dict(index=i,job=c['job'],prefix=moves,step=p['step'],transition=p,parent=edition.interface_signature().state_sha256,source=source.files.sha(f),before=b,after=n)
    source.files.write(source.HERE/'LATER_DUPLICATOR_9734.json',r);print(b['held'],b['belt'],b['refs'],len(b['master']),flush=True)
if __name__=='__main__':run()
