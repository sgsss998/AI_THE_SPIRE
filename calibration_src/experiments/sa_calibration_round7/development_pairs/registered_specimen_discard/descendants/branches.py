"""Verify all ten public controls after the split, including every targeted card and exclusion of both corpses."""
from ....deep_events.v70_encounters.verify import fork_each
from ....dome import descendants as base
from .. import source,session
from . import edition,position,move
from silent_env.runtime import UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
H=position.HERE

def run():
    cfg=source.campaign.read(H/'INPUT.json');_,job=source.data()
    e,s,before=source.replay(edition,job,cfg['prefix'][:-1]);f=source.step(s,before,170)
    start=session.cards(e);actions=source.legal(f)
    assert actions==[0,1,4,12,13,32,33,52,53,170]
    def one(a):
        prior=session.split_boss.ROWS(f.state.vector)
        g=source.step(s,f,a)
        assert not edition.checks.audit_transition(f,a,g) and not edition.checks.audit_frame(g)
        if 10<=a<60:
            target=a//10-1
            assert target in (0,2,4)
            post=session.split_boss.ROWS(g.state.vector)
            loss=prior[target][1]-post[target][1]
            assert loss==(5 if a%10==2 else 9)
            assert all(prior[j][1]==post[j][1] for j in range(5) if j!=target)
            return dict(action=a,target=target,damage=loss)
        if a==170:assert g.done and not g.state.vector[0]
        elif a==1:assert g.state.vector[900]>f.state.vector[900]
        else:assert len(session.cards(e)[0])==len(start[0])-1
        return dict(action=a,terminal=g.done)
    samples=fork_each(actions,one)
    blocked=[]
    for a in (22,23,42,43,14,54):
        steps=e._source._env.steps
        try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except (UnverifiedSemanticsError,InterfaceMismatch,ValueError):pass
        else:raise AssertionError(a)
        assert e._source._env.steps==steps
        blocked.append(a)
    mark=e._r7_following_split
    a,b=before.state.vector,f.state.vector
    first=tuple(cfg['rng']['ai']);end=tuple(cfg['after_rng']['ai'])
    assert move.corrected(mark,a,b,first,end).parent[7:10]==(6,0,0)
    assert move.corrected(mark,a,b,first,(end[0],end[1]^1,end[2])) is None
    alt=source.campaign.read(H/'ALT_PARENT_MOVE.json')
    post=tuple(map(int,alt['rows'][1]['objects']['ai']))
    assert move.corrected(mark,a,b,tuple(alt['ai_start']),post).parent[7:10]==(3,18,1)
    source.campaign.write(H/'BRANCHES.json',dict(signature=edition.interface_signature().state_sha256,actions=samples,
        denied=blocked,rejected_changed_rng=True,separate_actual_attack_parent=True))
    print(len(samples),len(blocked),flush=True)
if __name__=='__main__':run()
