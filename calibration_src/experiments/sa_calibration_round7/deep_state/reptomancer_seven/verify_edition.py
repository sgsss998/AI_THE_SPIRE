"""Replay the complete natural A20 route through the signed 3430/224 production stack."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ... import timed_gifts
from ...double_split import evidence
from ...selection_inventory.smoke_clock import paired
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from . import edition,audit

HERE=Path(__file__).resolve().parent

def agree(f,g):
    assert f.state.vector==g.state.vector and f.supported_actions==g.supported_actions and f.policy_mask==g.policy_mask
    assert f.page==g.page and f.action_gaps==g.action_gaps and f.engine_steps==g.engine_steps

def unchanged_slimes():
    result=[]
    for q in evidence.read():
        seed=q['seed'];line=q['actions'];old_e,old,orig=at(timed_gifts,seed,line);e,s,f=at(edition,seed,line)
        agree(f,orig);legal=[i for i,on in enumerate(f.supported_actions) if on]
        assert f.state.vector[1770]==7 and not edition.checks.audit_frame(f)
        a=204 if 204 in legal else 32
        n=step(s,f,a);o=step(old,orig,a);agree(n,o)
        assert not edition.checks.audit_transition(f,a,n)
        result.append(dict(seed=seed,inputs=len(line),action=a,all_legal=legal,identical_before_after=True))
    return result

def unchanged_clock():
    parent=lambda ep:_local_dependencies(paired.initial,candidate=SimpleNamespace(wrap=lambda p:ep))(None)
    _,old,orig=parent(timed_gifts);_,s,f=parent(edition);agree(f,orig);rows=[]
    for a,ticks in ((70,1),(71,1),(172,3),(223,1)):
        before=f
        orig=old.step(a,frame_id=orig.frame_id,action_version=orig.action_version,elapsed_ticks=ticks)
        f=s.step(a,frame_id=f.frame_id,action_version=f.action_version,elapsed_ticks=ticks)
        agree(f,orig)
        assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(before,a,f)
        rows.append(dict(action=a,elapsed=ticks,remaining=f.state.vector[-1],page=f.page))
    assert [r['remaining'] for r in rows]==[0,151,148,0] and f.page=='COMBAT_REWARD'
    return rows

def complete_route(sig):
    q=read(SEARCH/'health/after-seven-daggers.json');e=edition.make_engine();s=edition.make_session(e)
    f=s.reset(q['seed'],ascension=20,final_act=True);stages=[];frames=Counter();transitions=0
    for i,a in enumerate(q['actions']):
        assert len(f.state.vector)==3430 and len(f.supported_actions)==224
        assert f.action_version==sig.action_version and f.state.state_version==sig.state_version
        if i>=844:
            found=edition.checks.audit_frame(f);assert not found,(i,found)
            count=int(f.state.vector[1770]);frames[count]+=1
            if i in (844,851,868):
                z=audit.bodies(f,3323)
                stages.append(dict(input=i,bodies=[r[:7] for r in z[:count]],legal=[j for j,on in enumerate(f.supported_actions) if on],clock=f.state.vector[-1]))
            if i==868:
                bits=list(f.supported_actions);bits[20]=True
                forged=replace(f,supported_actions=tuple(bits),policy_mask=tuple(bits))
                assert any(x['kind']=='snake_dead_target' for x in edition.checks.audit_frame(forged))
                assert not any(f.supported_actions[j] for j in range(193,223))
        before=f;f=step(s,f,a)
        if i>=843:
            issues=edition.checks.audit_transition(before,a,f);assert not issues,(i,issues)
            transitions+=1
    assert f.done and f.state.vector[0]==0 and f.state.vector[3]==41 and f.state.vector[12:15]==(1,1,1)
    assert not edition.checks.audit_frame(f) and [len(x['bodies']) for x in stages]==[3,5,7]
    return dict(inputs=len(q['actions']),seed=q['seed'],from_neow=True,first_fight_input=844,act3_trace=stages,
                audited_fight_frames=frames,audited_transitions=transitions,floor=41,ending_hp=0,keys=f.state.vector[12:15],
                original_actions_sha256=sha256((SEARCH/'health/after-seven-daggers.json').read_bytes()).hexdigest())

def run():
    sig=edition.interface_signature();assert (sig.observation_dimension,sig.actions)==(3430,224)
    result=complete_route(sig);result.update(slimes=unchanged_slimes(),smoke=unchanged_clock(),signature=sig.metadata(),
        implementation={n:sha256((HERE/n).read_bytes()).hexdigest() for n in ('edition.py','audit.py','session.py')})
    write(HERE/'TIMED_GIFTS.json',result)
if __name__=='__main__':run()
