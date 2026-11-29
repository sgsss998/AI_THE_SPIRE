"""From the two original public selection windows, try each physical action under the candidate."""
import json,os,traceback
from .original import HERE,campaign
from . import edition
from ..angry_deaths.baseline import HERE as OLD
from ..following_combat.capture import replay,step
from ...wall.verify import legal
from ...combat_edges.last_stops.choices.session import cards
from ..v77.campaign import worker

def forked(fun):
    rd,wr=os.pipe();pid=os.fork()
    if not pid:
        os.close(rd)
        try:result=fun()
        except BaseException:result={'error':traceback.format_exc()}
        with os.fdopen(wr,'w') as out:json.dump(result,out)
        os._exit(0)
    os.close(wr)
    with os.fdopen(rd) as f:result=json.load(f)
    _,status=os.waitpid(pid,0)
    assert not status and 'error' not in result,result
    return result

def run():
    prior=campaign.read(OLD/'routes/1732.json')
    _,text=worker(prior['job'],edition.__name__,2000);route=json.loads(text)
    campaign.write(HERE/'ROUTE.json',route)
    print('route',route['reason'],route['engine_floor'],len(route['actions']),route['cause'],flush=True)
    proofs=campaign.read(HERE/'LIVE_DISCARD.json')['rows']
    e,s,f=replay(edition,prior['job'],prior['inputs'][:-1])
    card_rows=cards(e);card_idx={c[1]:i for i,c in enumerate(card_rows[0])}
    assert legal(f)==list(range(110,117)) and len(card_idx)==7
    rows=[]
    def two(first,second):
        g=step(s,f,110+first)
        assert not g.action_gaps and legal(g)==[110,111,112,113,114,115,179]
        undone=forked(lambda:undo(e,s,g,179,first,()))
        g=step(s,g,110+e._raw.hand_order.remaining.index(second))
        assert not g.action_gaps and legal(g)==[172,179,180]
        back=[forked(lambda j=j:undo(e,s,g,179+j,slot,(other,))) for j,(slot,other) in enumerate(((first,second),(second,first)))]
        g=step(s,g,172);objects=cards(e)
        return dict(first=first,second=second,discard=[card_idx[c[1]] for c in objects[1][len(card_rows[1]):]],
                    hand=[card_idx[c[1]] for c in objects[0]],undos=[undone,*back],after=g.action_gaps)
    for r in proofs:
        new=forked(lambda:two(r['first'],r['second']));rows.append(new)
    campaign.write(HERE/'BRANCHES.json',rows)
    bad=[(p,r) for p,r in zip(proofs,rows) if any(p[k]!=r[k] for k in ('first','second','hand','discard'))]
    assert not bad,bad[:2]
    e,s,f=replay(edition,prior['job'],route['actions'][:198]);assert legal(f)==[110,111,112]
    cards0=cards(e);idx={c[1]:i for i,c in enumerate(cards0[0])};res=[]
    def single(first,nextslot):
        g=step(s,f,110+first);assert not g.action_gaps and legal(g)==[110,111,172,179]
        if nextslot!=first:g=step(s,g,110+e._raw.hand_order.remaining.index(nextslot))
        assert e._raw.hand_order.selected==(nextslot,) and not g.action_gaps
        result=step(s,g,172);final=cards(e)
        assert cards0[0][nextslot][1] in [x[1] for x in final[1]]
        return dict(first=first,final=nextslot,gaps=result.action_gaps)
    for first in range(3):
        for nextslot in range(3):res.append(forked(lambda:single(first,nextslot)))
    campaign.write(HERE/'SINGLE.json',res)
    print('verified',len(rows),'double',len(res),'single',flush=True)

def undo(e,s,f,a,target,remaining):
    g=step(s,f,a);assert not g.action_gaps and e._raw.hand_order.selected==remaining and e._raw.hand_order.remaining[-1]==target
    return dict(action=a,back=target,retained=remaining)
if __name__=='__main__':run()
