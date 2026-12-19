"""Restore the registered public inputs exactly to the decision before and after taking the first Dazed."""
import gzip,json
from .source import HERE,files,parent
from ..following_combat.capture import step

def at(module=None,n=239):
    if module is None:module=parent.edition
    ref=parent.HERE/'originals/22.json.gz';q=json.loads(gzip.decompress(ref.read_bytes()));e=module.make_engine();s=module.make_session(e);f=s.reset(q['seed'])
    for r in q['rows'][:n]:
        if r['public_action'] is not None:f=step(s,f,r['public_action'])
    return e,s,f

def inspect():
    e,s,f=at()
    for j in (240,241):
        m=getattr(e,'_remaining_menu',None);v=f.state.vector
        print(j, bool(m),e._raw.choice_metadata['selection']['task_name'],v[26:29],v[2683:2691],[(c[0],c[1],c[3],c[4]) for c in m.objects[0]] if m else None,m.layout if m else None,flush=True)
        if j==240:f=step(s,f,110)
if __name__=='__main__':inspect()
