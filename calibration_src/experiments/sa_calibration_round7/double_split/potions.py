from tempfile import TemporaryDirectory
from experiments.sa_calibration_round6.reference import write,sha
from ..death_family.thief_rewards.observation.build import build
from . import evidence,candidate,verify,session
from ..grids.verify import step
from ..wall.verify import legal
def route(fixture,r,target):
    e,s,f=evidence.to(candidate,r['seed'],r['actions'][:-1]);source=e._source
    normal=source._capture;slot=[]
    def testing():
        if not slot:slot.append(fixture.give(source._env,f.engine_steps+1))
        return normal()
    source._capture=testing
    try:f=step(s,f,r['actions'][-1])
    finally:del source._capture
    index,=slot;v=f.state.vector;z=verify.rows(f)
    assert v[17+index] and not f.action_gaps and z[target][6]
    raw=75+session.ORDER[target]*5+index;a=session.coordinate(raw)
    assert a in legal(f) and verify.position(a)==target and s.from_storage(raw)==a
    binding=next(b for b in e._raw.bindings if b.policy_id==raw);original=source._env.clone()
    assert original.is_valid(binding.simulator_id) and original.step(binding.simulator_id)
    after=step(s,f,a);n=verify.rows(after);w=after.state.vector
    assert list(original.observe())==list(source._env.observe()) and w[17+index]==0 and n[target][1]==max(0,z[target][1]-20)
    assert [row[1] for i,row in enumerate(z) if i!=target]==[row[1] for i,row in enumerate(n) if i!=target]
    return dict(seed=r['seed'],fixture='add Fire Potion to an empty belt after second split',physical_target=target,
                policy_action=a,underlying_action=binding.simulator_id,potion_slot=index,prior_hp=z[target][1],after_hp=n[target][1])
def main():
    with TemporaryDirectory() as folder:
        fixture=build(folder,evidence.HERE/'belt_fixture.cpp','_r7_seven_belt_fixture')
        out=[route(fixture,r,j) for r in evidence.read() for j in ((0,2) if r['seed']==evidence.SEEDS[0] else (3,6))]
    write(evidence.HERE/'POTIONS.json',dict(cases=out,source=sha(evidence.HERE/'belt_fixture.cpp')))
    print(len(out))
if __name__=='__main__':main()
