"""Exercise both hidden state corrections through the versioned model interface."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.policy_event_integration.session import load_extension
from experiments.retail_map_layout193.later import route_fixture
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round5.reference import sha, write
from . import decision_details
from .deep_state.verify import actual_choice
from .death_family.thief_rewards.observation.build import build
from .match_board import verify as table
from .oracles.physical import audit_frame
from .wall.verify import step

HERE = Path(__file__).resolve().parent


def verify():
    sig = decision_details.interface_signature().metadata()
    assert sig["observation_dimension"] == 3152
    evidence = json.loads((table.EXPERIMENTS/"match_retail193/SAME_SEED.json").read_bytes())
    route = evidence["paired"][0]["prefix"]
    twins = []
    for side in range(2):
        engine = decision_details.make_engine()
        session = decision_details.make_session(engine)
        frame = session.reset(10)
        for aid in route:
            frame = step(session,frame,aid)
        if side:
            load_extension(table.BUILD,table.PIN).swap_unseen(engine._source._env,0,1)
        for aid in (110,110):
            frame = step(session,frame,aid)
        twins.append((engine,session,frame))
    a,b = [r[2] for r in twins]
    assert a.state.vector[:3127]==b.state.vector[:3127] and a.supported_actions==b.supported_actions
    changes=[i for i,(x,y) in enumerate(zip(a.state.vector,b.state.vector,strict=True)) if x!=y]
    assert changes == [3127,3129] and not audit_frame(a) and not audit_frame(b)
    revealed = []
    for e,s,f in twins:
        g=table.flip(s,e,f,0)
        assert not audit_frame(g) and g.state.vector[323]==f.state.vector[3127]
        revealed.append(int(g.state.vector[323]))
    with TemporaryDirectory() as tmp:
        entry=route_fixture(tmp)
        setup=build(tmp,HERE/"deep_state/pair.cpp","_r7_deep_surrounded_pair")
        choose=_local_dependencies(actual_choice,v10=decision_details)
        routes=[choose(entry,setup,target) for target in range(2)]
        left,right=[r[2] for r in routes]
        assert left.state.vector[:-1]==right.state.vector[:-1] and left.supported_actions==right.supported_actions
        assert [left.state.vector[-1],right.state.vector[-1]]==[1,2]
        endings=[]
        for e,s,f,_ in routes:
            assert not audit_frame(f)
            for _ in range(2):
                f=step(s,f,170)
                assert not audit_frame(f)
            endings.append(dict(hp=f.state.vector[0],done=f.done))
        assert [r["hp"] for r in endings]==[0,19]
    broken=replace(a,state=replace(a.state,vector=a.state.vector[:-1]+(2,)))
    assert any(x["kind"]=="invalid_shield_spear_facing" for x in audit_frame(broken))
    write(HERE/"oracles/PHYSICAL_COLLISIONS.json",dict(interface=sig,board_changes=changes,
           old_board_equal_fields=3127,old_board_equal_actions=193,first_flip=revealed,
           actual_board=sha(HERE/"match_board/RESULT.json"),shield_spear_facing=[1,2],
           old_pincer_equal_fields=3127,pincer_continuation=[170,170],pincer_endings=endings,
           original_game_damage=sha(HERE/"deep_state/RESULT.json")))
    print("S3152 reveals both prior collisions and predicts both first flips and both Shield/Spear continuations")


if __name__ == "__main__":
    verify()
