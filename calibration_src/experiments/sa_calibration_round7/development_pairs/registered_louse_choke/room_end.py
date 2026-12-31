"""Trace the registered run from the old stop to the first same-room victory or death."""
import gzip,json
from . import source,edition
def run(i,e=None,s=None,f=None):
    if e is None:e,s,f=source.before(i,edition)
    job,old,_=source.register()[i];oldlen=len(old['actions']);n=oldlen-1;floor=f.state.vector[3]
    saved=json.loads(gzip.decompress((source.HERE/'routes'/f'{i}.json.gz').read_bytes()));timing=[]
    for j,a in enumerate(saved['actions'][n:],n):
        before=f
        names=e._source._backend.CARD_IDS
        pos=a%10 if a<60 else None
        card=names[int(f.state.vector[1253+6*pos])-1] if pos is not None and f.page=='DELEGATED' and f.state.vector[7] else None
        f=source.step(s,f,a)
        timing.append(dict(step=j+1,action=a,card=card,from_page=before.page,to_page=f.page,hp=f.state.vector[0],cash=f.state.vector[2]))
        if f.done or f.state.vector[3]!=floor or not f.state.vector[7] or f.page in ('COMBAT_REWARD','REWARD_UNVERIFIED') or not source.legal(f):break
    source.campaign.write(source.HERE/f'ROOM_END_{i}.json',dict(signature=edition.interface_signature().state_sha256,floor=floor,from_step=n,edges=timing))
    print(i,timing[-1],flush=True)
if __name__=='__main__':
    for i in source.TARGETS:run(i)
