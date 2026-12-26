"""An added Singing Bowl may change only its inventory slot and the card picker's alternative."""
from . import candidate,session
from .source import HERE,files,loot

def run():
    src=files.read(HERE/'INPUT_1750.json')
    e,s,f=loot.replay(candidate,src['job'],src['inputs'][:-1]);f=loot.step(s,f,src['inputs'][-1])
    owner=e._inner.delegate._reward;p=owner.p
    j=next(j for j,r in enumerate(owner.rows) if r[:2]==(2,session.BOWL))
    env=e._source._env;copy=env.clone();start=session.star.effects.reader().streams(env)[1]
    assert copy.step(81+j);after=tuple(copy.observe());end=session.star.effects.reader().streams(copy)[1]
    assert session.acquired(p.base,after,session.BOWL,start,end)
    tested=[]
    for name,idx in [('HP',0),('wallet',2),('belt',17),('maximum HP',1),('deck upgrade',707),('relic charge',33+int(p.base[23])*2)]:
        bad=list(after);bad[idx]+=1
        assert not session.acquired(p.base,tuple(bad),session.BOWL,start,end);tested.append(name)
    rows=[after[k:k+6] for k in range(322,706,6) if after[k]]
    assert session.expected_rows(owner.rows,rows,j) and rows[-1]==session.OPTION
    for name,bad in [('lost bowl option',rows[:-1]),('extra bowl option',rows+[session.OPTION]),('reordered existing cards',list(reversed(rows)))]:
        assert not session.expected_rows(owner.rows,bad,j);tested.append(name)
    files.write(HERE/'NEGATIVE.json',dict(signature=candidate.interface_signature().state_sha256,rejected=tested))
    print(len(tested),flush=True)
if __name__=='__main__':run()
