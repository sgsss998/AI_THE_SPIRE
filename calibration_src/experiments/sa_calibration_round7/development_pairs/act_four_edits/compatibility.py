"""Compare paired normal-opening S, all action bits, terminal flag and native clone results."""
from . import retail_profile
from ..three_key_endgame import dream_edition
from .paired import sim,campaign,HERE
def run():
    engines=[]
    for ed in (dream_edition,retail_profile):
        e,s,f=sim.at(ed,601939345407460921,[]);engines.append([e,s,f])
    steps=0;clones=0
    for i in range(40):
        (e1,s1,f1),(e2,s2,f2)=engines
        assert f1.state.vector==f2.state.vector and (f1.supported_actions,f1.action_gaps,f1.done)==(f2.supported_actions,f2.action_gaps,f2.done)
        if i in (0,11,27):
            for code in range(146):
                a,b=e1._source._env.clone(),e2._source._env.clone()
                if a.is_valid(code):
                    assert b.is_valid(code) and a.step(code) and b.step(code) and tuple(a.observe())==tuple(b.observe());clones+=1
                else:assert not b.is_valid(code)
        if f1.done or not any(f1.supported_actions):break
        act=next(j for j,x in enumerate(f1.supported_actions) if x)
        for pair in engines:pair[2]=sim.step(pair[1],pair[2],act)
        steps+=1
    assert steps==40 and clones>0
    sig=retail_profile.interface_signature()
    campaign.write(HERE/'COMPATIBLE.json',dict(ordinary_decisions=steps,clone_actions=clones,checked_fields=['all S coordinates','supported and unverified A','terminal','independent clone result'],signature=sig.state_sha256,S=sig.observation_dimension,A=len(f1.supported_actions)))
if __name__=='__main__':run()
