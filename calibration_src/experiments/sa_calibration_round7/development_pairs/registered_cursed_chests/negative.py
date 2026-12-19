"""Corrupt one cause at a time in the original opening transition and require rejection."""
from dataclasses import replace
from unittest.mock import patch
from . import candidate,session
from .capture import HERE,files,replay,step

def cell(frame,index,value):
    row=list(frame.state.vector);row[index]=value
    return replace(frame,state=replace(frame.state,vector=tuple(row)))

def run():
    results=[]
    for i in (3916,5887,9438):
        item=files.read(HERE/f'INPUT_{i}.json');e,s,prior=replay(candidate,item['job'],item['inputs'][:-1])
        with patch.object(session, 'confirms', wraps=session.confirms) as transition:
            published=step(s,prior,110)
        if published.page!='COMBAT_REWARD' or transition.call_count!=1:
            raise ValueError(('missing original opening transition',i))
        prior,after,start,end,ids=transition.call_args.args
        end=tuple(end)
        if not session.confirms(prior,after,start,end,ids):raise ValueError(('actual opening rejected',i))
        v=after.state.vector
        checks=[('wrong RNG counter',prior,after,end[:2]+(end[2]+1,)),
                ('wrong wallet',prior,cell(after,2,v[2]+1),end),
                ('wrong health',prior,cell(after,0,v[0]-1),end),
                ('wrong step',prior,replace(after,engine_steps=after.engine_steps+1),end)]
        if i==5887:
            off=next(j for j in range(32,112,2) if v[j]==session.WARD)+1
            checks.append(('ward stayed charged',prior,cell(after,off,v[off]+1),end))
        else:
            last=706+2*(int(v[22])-1)
            checks.append(('different added card',prior,cell(after,last,v[last]+1),end))
        for cause,a,b,stop in checks:
            if session.confirms(a,b,start,stop,ids):raise ValueError((i,cause))
            results.append(dict(index=i,change=cause,rejected=True))
    files.write(HERE/'NEGATIVE.json',results);print(len(results),flush=True)
if __name__=='__main__':run()
