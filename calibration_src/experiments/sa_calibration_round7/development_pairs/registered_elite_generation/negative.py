"""Reject altered relic pickup benefits, random draws, and disappearance of unchosen rewards."""
from . import candidate,session
from .source import HERE,files,loot

def checks():
    src=files.read(HERE/'INPUT_8895.json')
    e,s,f=loot.replay(candidate,src['job'],src['inputs'][:-1]);f=loot.step(s,f,src['inputs'][-1])
    owner=e._inner.delegate._reward
    j=next(j for j,r in enumerate(owner.rows) if r[0]==2 and int(r[1])==session.chests.WHET)
    env=e._source._env;before=owner.p.base;copy=env.clone()
    start=session.effects.reader().streams(env)[1];assert copy.step(81+j)
    end=session.effects.reader().streams(copy)[1];after=tuple(copy.observe())
    item=session.chests.WHET;assert session.acquired(before,after,item,start,end)
    tested=[]
    for label,index in [('gold',2),('max HP',1),('wrong upgraded card',707),('counter',33+2*int(before[23]))]:
        values=list(after);values[index]+=1
        assert not session.acquired(before,tuple(values),item,start,end);tested.append(label)
    assert not session.acquired(before,after,item,start,start);tested.append('unconsumed upgrade RNG')
    right=owner.rows[:j]+owner.rows[j+1:];assert session.expected_rows(owner.rows,right,j)
    for label,wrong in [('other relic removed',[r for r in right if r[0]!=2]),('order reversed',list(reversed(right)))]:
        assert not session.expected_rows(owner.rows,wrong,j);tested.append(label)
    files.write(HERE/'NEGATIVE.json',dict(signature=candidate.interface_signature().state_sha256,rejected=tested))
    print(tested,flush=True)
if __name__=='__main__':checks()
