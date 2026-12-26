"""Exhaust the physical choices in each retained v70 event from its real simulator prefix."""
from collections import Counter
from itertools import permutations
from random import Random
import os,json,traceback
from ...episode import select
from ...match_board.observation import faces
from ...match_inventory.session import board
from ...event_results.session import relics,OMAMORI
from ..augmenter import session as aug
from . import sample,candidate,omamori
def fork_each(jobs,one):
    # Each child inherits the identical entire public session. Child state never leaks into the next branch.
    results=[]
    for job in jobs:
        inp,out=os.pipe();child=os.fork()
        if child==0:
            os.close(inp)
            try:data=one(job)
            except BaseException:data=dict(error=traceback.format_exc(),job=job)
            os.write(out,json.dumps(data).encode());os.close(out);os._exit(0)
        os.close(out)
        with os.fdopen(inp) as source:data=json.load(source)
        _,code=os.waitpid(child,0);assert code==0 and 'error' not in data,data
        results.append(data)
    return results

def augment():
    orig=sample.read(sample.HERE/'ORIGINAL_RULES.json');pos=orig['positions'];e,s,f=sample.at(sample.AUGMENT,candidate,349);v=f.state.vector
    deck=aug.current_deck(e);actual=e._source._backend.CARD_IDS;charge=dict(relics(v))[OMAMORI];assert charge==3 and len(pos)==23
    def pair(job):
        i,j,fa,r1,fb,r2=job;idx=pos.index(i);sel=sample.step(s,f,110+idx)
        assert sel.state.vector[325+6*idx] and aug.current_deck(e)==deck and sel.policy_mask==sel.supported_actions
        completed=sample.step(s,sel,110+pos.index(j));w=completed.state.vector;after=aug.current_deck(e)
        assert completed.page=='PERMANENT_CARD_LEAVE' and sample.keys(completed)==[110]
        before=[actual[deck[n][0]-1] for n in (i,j)];generated,rng=omamori.generated(before,orig_base)
        assert list(generated)==[fa,fb] and list(rng)==r2
        remaining=tuple(c for k,c in enumerate(deck) if k not in (i,j));acquired=[face for s,face in zip(before,(fa,fb)) if s!='Normality']
        assert after[:len(remaining)]==remaining and [actual[z[0]-1] for z in after[len(remaining):]]==acquired
        assert dict(relics(w))[OMAMORI]==charge-before.count('Normality') and list(aug.reader().streams(e._source._env)[1])==r2
        mapped=sample.step(s,completed,110);assert mapped.state.vector[6]==5 and mapped.state.vector[:6]==v[:6]
        return dict(first=i,second=j,acquired=acquired,removed=len(deck)-len(after),charge_wire=dict(relics(w))[OMAMORI])
    orig_base=aug.reader().streams(e._source._env)[1]
    tested=fork_each(orig['pairs'],pair)
    assert sum(bool(p['removed']) for p in tested)==44
    # A second click on the same object deselects, including the curse.
    cm=110+pos.index(13);x=sample.step(s,f,cm);y=sample.step(s,x,cm)
    assert not y.state.vector[28] and aug.current_deck(e)==deck and not y.supported_actions[177]
    return dict(seed=sample.AUGMENT,physical_positions=pos,original_deck=len(deck),pairs=tested,original_curse_blocked=44)

def match():
    e,s,intro=sample.at(sample.MATCH,candidate,279)
    assert intro.page==board.INTRO and sample.keys(intro)==[105,110] and intro.policy_mask==intro.supported_actions
    rules=sample.step(s,intro,110);f=sample.step(s,rules,110);start=board.deck(f.state.vector);layout=faces(e,f)
    def tile(frame,i,attempts=5):
        return next(a for a,b in board.read_board(e._raw,attempts).bindings().items() if b==81+i)
    def pair(job):
        i,j=job;selected=sample.step(s,f,tile(f,i));assert board.read_board(e._raw,5).first==i
        out=sample.step(s,selected,tile(selected,j));pair=tuple(layout[2*i:2*i+2]);hit=pair==layout[2*j:2*j+2]
        assert board.deck(out.state.vector)==start+((pair,) if hit else ())
        assert out.state.vector[:3]==f.state.vector[:3] and out.state.vector[32:112]==f.state.vector[32:112] and out.policy_mask==out.supported_actions
        return dict(first=i,second=j,hit=hit)
    tested=fork_each(list(permutations(range(12),2)),pair)
    old=faces(e,f);f=sample.step(s,f,105);assert not f.state.vector[17] and faces(e,f)==old
    while f.page==board.PLAY:f=sample.step(s,f,next(a for a in sample.keys(f) if 110<=a<122))
    assert f.page==board.COMPLETE and sample.step(s,f,110).state.vector[6]==5
    return dict(seed=sample.MATCH,physical_layout=layout,pairs=tested,return_to_map=True,discard=True)

def goop():
    e,s,f=sample.at(sample.GOOP,candidate,93)
    def one(a):
        out=sample.step(s,f,a);v=f.state.vector;w=out.state.vector
        assert w[:3]==((35,66,47) if a==110 else (46,66,47-v[2981]))
        assert out.page=='EVENT_RESULT' and sample.keys(out)==[105,110] and out.policy_mask==out.supported_actions
        assert w[32:112]==v[32:112] and aug.current_deck(e)==original
        dropped=sample.step(s,out,105);assert sample.keys(dropped)==[110]
        mapped=sample.step(s,dropped,110);assert mapped.state.vector[6]==5 and mapped.state.vector[:3]==w[:3]
        return dict(choice=a,hp=w[0],gold=w[2],unchanged_deck=len(original),controls=sample.keys(out),after_discard=sample.keys(dropped))
    original=aug.current_deck(e)
    return dict(seed=sample.GOOP,rows=fork_each((110,111),one))
def continued(seed,entry,preferred):
    e,s,f=sample.at(seed,candidate,entry);rng=Random(seed);visits=Counter();actions=[];first=None
    for i in range(1200):
        ids=sample.keys(f)
        if f.done or not ids:break
        aid=preferred[i] if i<len(preferred) else select(f,ids,rng,'survival',visits)
        if f.action_gaps and first is None:first=dict(step=entry+i,page=f.page,problems=f.action_gaps)
        actions.append(aid);f=sample.step(s,f,aid)
    return dict(seed=seed,prior=entry,actions=actions,total=entry+len(actions),floor=int(f.state.vector[3]),hp=int(f.state.vector[0]),terminal=f.done,page=f.page,rights=sample.keys(f),gaps=f.action_gaps,first_partial=first)
if __name__=='__main__':
    import sys
    for name,fn in [('AUGMENT',augment),('MATCH',match),('GOOP',goop)]:
        if name in sys.argv or len(sys.argv)==1:
            data=fn();sample.write(sample.HERE/(name+'.json'),data);print(name,'verified',flush=True)
    if 'CONTINUED' in sys.argv or len(sys.argv)==1:
        rows=[continued(seed,n,path) for seed,n,path in [(sample.GOOP,93,[110,110]),(sample.MATCH,279,[]),(sample.AUGMENT,349,[122,110,110])]]
        sample.write(sample.HERE/'CONTINUED.json',rows);print([(r['seed'],r['terminal'],r['floor'],r['page']) for r in rows],flush=True)
