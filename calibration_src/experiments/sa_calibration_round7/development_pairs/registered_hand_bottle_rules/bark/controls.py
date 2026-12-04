"""Exercise every ordered pair at each possible original Soul arrival boundary and check rejected inputs."""
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from .. import source
from . import edition,souls

def one(spec):
    first,second,wait=spec;c=source.campaign.read(source.HERE/'CASE_524.json')
    e,s,f=source.replay(edition,c['job'],(*c['prefix'],110,70,172))
    hand,pile=edition.physical.single.objects(e._source._env)
    assert len(pile)==7 and list(s.board.pending)==[r[1] for r in pile[-2:]]
    for _ in range(wait):f=source.step(s,f,souls.WAIT)
    pending=s.board.pending
    assert (souls.WAIT in source.legal(f))==bool(pending)
    f=source.step(s,f,110+first)
    assert edition.physical.single.objects(e._source._env)==(hand,pile)
    final=source.step(s,f,110+second)
    issues=edition.checks.audit_frame(final)+edition.checks.audit_transition(f,110+second,final)
    assert not issues,issues
    known=(pile[first],pile[second])
    restored=tuple((*c[:4],c[3] if c[1] in pending else min(c[4],0),*c[5:]) for c in known)
    new_hand,discard=edition.physical.single.objects(e._source._env)
    assert new_hand==hand+restored and discard==tuple(c for i,c in enumerate(pile) if i not in (first,second))
    return dict(first=first,second=second,landings=wait,returned=[(x[1],x[4]) for x in restored],remaining=[x[1] for x in discard])

def negative():
    c=source.campaign.read(source.HERE/'CASE_524.json')
    e,s,f=source.replay(edition,c['job'],(*c['prefix'],110,70,172))
    state=edition.physical.single.objects(e._source._env);early=f
    f=source.step(s,f,110)
    try:source.step(s,early,111)
    except StaleFrameError:pass
    else:raise AssertionError('Old mark reused')
    f=source.step(s,f,110)
    assert s.board.first==-1 and edition.physical.single.objects(e._source._env)==state
    for a in (109,117,172):
        try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except UnverifiedSemanticsError:pass
        else:raise AssertionError('Nonexistent control accepted')
    f=source.step(s,f,223);f=source.step(s,f,223)
    assert not s.board.pending
    try:s.step(223,frame_id=f.frame_id,action_version=f.action_version)
    except UnverifiedSemanticsError:pass
    else:raise AssertionError('Third landing accepted')
    assert edition.physical.single.objects(e._source._env)==state
    return ['stale grid frame','out-of-range slots','nonexistent confirm','third landing','undone mark kept every card in discard']

if __name__=='__main__':
    work=[(i,j,k) for k in (0,1,2) for i,j in permutations(range(7),2)]
    with ProcessPoolExecutor(max_workers=2) as pool:results=list(pool.map(one,work,chunksize=4))
    source.campaign.write(edition.HERE/'ALL_TARGETS.json',dict(signature=edition.interface_signature().state_sha256,
        branches=results,negatives=negative(),raw_route=source.campaign.sha(source.HERE/'CASE_524.json')))
    print(len(results),'target and timing cases passed',flush=True)
