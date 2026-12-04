import pytest
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round7.combat_edges.last_stops.poison_split import verify,nested
from experiments.sa_calibration_round7.death_family.verify import to,step
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError


@pytest.mark.parametrize("suffix,hp,threshold", [("0--40-10",40,False),("12--32-2",72,True)])
def test_poison_is_resolved_before_the_new_child_health_is_read(suffix,hp,threshold):
    path=verify.run.HERE/("run-54073952-"+suffix+".json")
    r=verify.read(path);e,s,f=to(verify.candidate,r['seed'],r['actions'][:-1]);v=f.state.vector
    assert (v[994]>v[995]//2)==threshold and v[994]-v[1011]==hp
    g=step(s,f,170)
    assert g.state.vector[994]==g.state.vector[1098]==hp and not g.state.vector[1046] and any(g.supported_actions)


def test_all_three_living_original_occurrences_are_independently_targetable():
    data=verify.read(verify.HERE/'NESTED.json')
    expected={14:[55,26,0,0,26],24:[64,17,0,0,26],54:[64,26,0,0,17]}
    assert {r['a']:r['hp'] for r in data['branches'] if r['a'] in expected}==expected
    r=verify.read(verify.HERE/'ROUTE-12--32-2.json')['continued']
    for chosen,hp in expected.items():
        e,s,f=to(nested,r['seed'],r['actions'])
        for dead in [34,44]:
            with pytest.raises(UnverifiedSemanticsError):s.step(dead,frame_id=f.frame_id,action_version=f.action_version)
        g=step(s,f,chosen);assert [g.state.vector[994+52*j] for j in range(5)]==hp
        with pytest.raises(StaleFrameError):s.step(chosen,frame_id=f.frame_id,action_version=f.action_version)


def test_original_monsters_are_inserted_by_horizontal_position():
    a=dump(('actions.common.SpawnMonsterAction#update',))['actions.common.SpawnMonsterAction']['update()V']
    assert sum('drawX:F' in op for op in a)==2 and any('MonsterGroup.addMonster' in op for op in a)
    b=dump(('monsters.exordium.AcidSlime_L#takeTurn',))['monsters.exordium.AcidSlime_L']['takeTurn()V']
    assert sum('AcidSlime_M.<init>(FFII)V' in x for x in b)==2 and sum('currentHealth:I' in x for x in b)==2
    assert len(verify.sources()['methods'])==4
