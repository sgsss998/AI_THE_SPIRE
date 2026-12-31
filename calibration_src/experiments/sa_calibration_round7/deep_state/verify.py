from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.retail_map_layout193.later import route_fixture,evidence
from experiments.sa_calibration_round6.reference import write,sha
from .. import shrine_choices as v10
from ..deep.entry import prepared
from ..grids.verify import step
from ..death_family.thief_rewards.observation.build import build
from .original import check
from .collision import branch
from .facing import facing

HERE=Path(__file__).resolve().parent


def actual_choice(route,setup,target):
    e,s,room=prepared(v10,35,lambda core:route.enter(core,4,1))
    assert facing(e,room)==0
    capture=e._source._capture;calls=[]
    def same_player():
        if not calls and setup.facing(e._source._env):
            setup.conditional_player(e._source._env)
            calls.append(True)
        return capture()
    e._source._capture=same_player
    try:f=step(s,room,110)
    finally:del e._source._capture
    assert len(calls)==1 and facing(e,f)==2
    v=f.state.vector;ids=e._source._backend.CARD_IDS
    slot=next(i for i in range(10) if v[1253+6*i] and ids[int(v[1253+6*i])-1]=='Strike_G' and f.supported_actions[10+i] and f.supported_actions[20+i])
    a=10+10*target+slot
    g=step(s,f,a);assert facing(e,g)==1+target
    assert g.state.vector[994]==v[994] and g.state.vector[1046]==v[1046]
    return e,s,g,a


def sample(routes,truth):
    states=[]
    for e,s,f in routes:
        v=f.state.vector
        states.append(dict(hp=int(v[0]),damage=[int(v[1001]),int(v[1053])],hits=[int(v[1002]),int(v[1054])],
                           mask=[i for i,on in enumerate(f.supported_actions) if on],orientation=facing(e,f),done=f.done))
    return states


def run():
    truth=check()
    with TemporaryDirectory() as tmp:
        route=route_fixture(tmp);setup=build(tmp,HERE/'pair.cpp','_r7_deep_surrounded_pair')
        # Ordered control for ordinary damage. The two starting UI states are already distinguishable.
        normal=[branch(v10,route,setup,i,False) for i in range(2)]
        controls=sample(normal,truth)
        for face,r in enumerate(controls):
            assert r['damage']==[truth[(face,j,0,base)] for j,base in enumerate((14,6))]
        choices=[actual_choice(route,setup,j) for j in range(2)]
        side_actions=[x[3] for x in choices]
        branches=[x[:3] for x in choices]
        f,g=[r[2] for r in branches]
        assert f.state.vector==g.state.vector and len(f.state.vector)==3127 and f.supported_actions==g.supported_actions
        old=sample(branches,truth)
        for face,r in enumerate(old):assert r['damage']==[truth[(face,j,1,base)] for j,base in enumerate((14,6))]
        assert [r['orientation'] for r in old]==[1,2]
        stages=[old]
        for _ in range(2):
            branches=[(e,s,step(s,frame,170)) for e,s,frame in branches]
            stages.append(sample(branches,truth))
        for face,r in enumerate(stages[1]):assert r['damage'][1]==truth[(face,1,0,10)] and r['hits'][1]==4
        assert stages[-1][0]['done']!=stages[-1][1]['done']
        local=evidence(4)[2]
    result=dict(fixed_scope='Silent A20, Act 4, Shield and Spear. Directed setup includes one Intangible and minus six Strength. Both branches then use public Strike on different enemies, followed by the same End Turn twice.',
                equal_predecessor_dimensions=[len(f.state.vector),len(f.supported_actions)],target_actions=side_actions,continuation=[170,170],
                original_measured_damage_cases=len(truth),original_map_capture=local['digest'],ordinary_damage_control=controls,stages=stages,
                source_sha=sha(HERE/'facing.py'),reader_sha=sha(HERE/'facing.cpp'))
    write(HERE/'RESULT.json',result);print(result['target_actions'],[(z[0]['hp'],z[1]['hp'],z[0]['orientation'],z[1]['orientation']) for z in stages])


if __name__=='__main__':run()
