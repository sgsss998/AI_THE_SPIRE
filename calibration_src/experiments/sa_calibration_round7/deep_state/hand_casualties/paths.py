"""Replay v57 compact right-slime targets at their original object positions."""
from ... import campaign as io
from ...grids.verify import step
from ..gremlin_leader.session import target_id
from ...death_family import session as family
from .survey import HERE
from . import candidate

def example(row,edition=candidate):
    e=edition.make_engine();s=edition.make_session(e);f=s.reset(row['seed']);line=[];changed=[]
    for i,old in enumerate(row['actions']):
        a=old
        if row['seed']==6865764266203531324 and f.state.vector[1770]==3 and f.state.vector[6]==9:
            bodies=family.r3.ordinary.observer().inspect(e._source._env)
            if bodies['physical_order']==[0,-1,1] and len(bodies['rows'])==2:
                a=target_id(old,(0,-1,1))
        if a!=old:changed.append((i,old,a))
        if a is None or not f.supported_actions[a]:raise ValueError((row['seed'],i,old,a,f.page,f.action_gaps))
        f=step(s,f,a);line.append(a)
    return e,s,f,line,changed
if __name__=='__main__':
    for q in io.read(HERE/'BASELINE.json'):
        e,s,f,_,tr=example(q)
        print(q['seed'],tr,f.page,f.action_gaps,[i for i,x in enumerate(f.supported_actions) if x],flush=True)
