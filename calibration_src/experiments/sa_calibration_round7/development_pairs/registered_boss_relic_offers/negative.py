"""Reject stale, shifted, duplicate, unbacked and disabled gift actions before mutation."""
from types import SimpleNamespace
from experiments.reward_ui_adapter.adapter import Unsupported
from . import source,session,edition
from ..act_two_registered_grids.paired import fork_test

def check(e,s,f):
    f=source.step(s,f,110)
    owner=e._inner.delegate._reward;assert isinstance(owner,session.Reward)
    stale=owner.token
    f=source.step(s,f,172)
    p=owner.provider;packet=p.peek();rows=owner.rows;v=packet.base
    results=[]
    def rejects(label,fn):
        original=p.backend._current
        try:fn()
        except Unsupported:results.append(label)
        else:raise AssertionError(label)
        assert p.peek()==packet and original is p.backend._current
    rejects('expired confirmation',lambda:owner.step(172,token=stale))
    rejects('unavailable fourth take',lambda:owner.step(113,token=owner.token))
    rejects('foreign token',lambda:owner.step(110,token='old'))
    g=p.backend._current
    def fake(label,**replacements):
        data=dict(raw_base=g.raw_base,engine_steps=g.engine_steps,packet_sha256=g.packet_sha256,choice_metadata=g.choice_metadata,backend_mask=g.backend_mask)
        data.update(replacements)
        proxy=SimpleNamespace(backend=SimpleNamespace(_current=SimpleNamespace(**data)))
        rejects(label,lambda:session.shelf(proxy,packet))
    choices=[dict(x) for x in g.choice_metadata['choices']]
    choices[0]['slot']=1
    fake('shifted physical source',choice_metadata=dict(g.choice_metadata,choices=choices))
    flags=list(g.backend_mask);flags[81]=False
    fake('disabled physical source',backend_mask=flags)
    for j in range(3):
        t=p.backend._env.clone();t.step(81+j);w=list(t.observe())
        bad=list(w);bad[32+2*int(v[23])]=rows[(j+1)%3][1]
        rejects('different granted object '+str(j),lambda:session.expected(v,rows,j,bad))
        bad=list(w);bad[33+2*int(v[23])]+=1
        rejects('different counter '+str(j),lambda:session.expected(v,rows,j,bad))
        bad=list(w);bad[0]-=1
        rejects('incorrect health '+str(j),lambda:session.expected(v,rows,j,bad))
        bad=list(w);bad[323]=bad[329]
        rejects('duplicate remaining shelf '+str(j),lambda:session.expected(v,rows,j,bad))
    return results

def run():
    c=source.record(2505);e,s,f=source.replay(edition,c['job'],c['inputs'][:-1])
    out=fork_test(check,e,s,f)
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,denied=out))
    print(len(out),flush=True)
if __name__=='__main__':run()
