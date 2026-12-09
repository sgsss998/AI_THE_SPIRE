"""Use revealed original physical cards and independently compare each simulated flip."""
from collections import Counter
import json
from pathlib import Path

from experiments.match_play193.board import read_board
from experiments.match_play193 import session as original
from experiments.match_play193.hidden import BUILD, PIN
from experiments.policy_event_integration.session import load_extension
from experiments.sa_calibration_round5.reference import sha, write
from .. import board_and_campfire
from ..wall.verify import step
from .observation import faces

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[1]


def enter(seed, actions):
    engine = board_and_campfire.make_engine()
    session = board_and_campfire.make_session(engine)
    frame = session.reset(seed)
    for a in actions:
        frame = step(session, frame, a)
    assert frame.page == original.INTRO, (seed,frame.page)
    first = faces(engine,frame)
    for page in (original.RULES,original.PLAY):
        frame = step(session,frame,110)
        assert frame.page == page and faces(engine,frame) == first
    return engine,session,frame,first


def flip(session,engine,frame,cell):
    v = frame.state.vector
    board = read_board(engine._raw,int(v[326]))
    aid = next(a for a,e in board.bindings().items() if e == 81+cell)
    assert frame.supported_actions[aid]
    return step(session,frame,aid)


def verify():
    examples = json.loads((HERE/"SURVEY.json").read_bytes())["rows"]
    recovered = []
    for record in examples:
        e,s,f,initial = enter(record["seed"], record["actions"])
        identifiers, upgrades = initial[::2], initial[1::2]
        assert all(identifiers) and not any(upgrades)
        assert all(n % 2 == 0 for n in Counter(identifiers).values())
        added = []
        for _ in range(5):
            board = read_board(e._raw,int(f.state.vector[326]))
            pos = board.selectable[0]
            other = next(i for i in board.selectable if i!=pos and identifiers[i]==identifiers[pos])
            old = original.deck(f.state.vector)
            f = flip(s,e,f,pos)
            assert int(f.state.vector[323+pos*6]) == identifiers[pos]
            f = flip(s,e,f,other)
            assert original.deck(f.state.vector) == old+((identifiers[pos],0),)
            added.append((pos,other,identifiers[pos]))
        assert f.page == original.COMPLETE
        f = step(s,f,110)
        assert f.state.vector[6] == 5 and not any(faces(e,f)) and any(f.supported_actions)
        recovered.append(dict(seed=record["seed"],gained_pairs=added,final_page=f.page))
    evidence = EXPERIMENTS/"match_retail193/SAME_SEED.json"
    originals = json.loads(evidence.read_bytes())["paired"]
    e,s,f,initial = enter(10,originals[0]["prefix"])
    known = {int(k):name for row in originals for k,name in row["covered_physical"].items()}
    assert sorted(known) == list(range(12))
    assert [e._source._backend.CARD_IDS[int(n)-1] for n in initial[::2]] == [known[i] for i in range(12)]
    assert not any(initial[1::2])
    other,t,g,before = enter(10,originals[0]["prefix"])
    assert g.state.vector == f.state.vector and before == initial
    load_extension(BUILD,PIN).swap_unseen(other._source._env,0,1)
    changed = faces(other,g)
    assert tuple(e._source._env.observe()) == tuple(other._source._env.observe()) and g.supported_actions == f.supported_actions
    assert changed[0:4] == initial[2:4]+initial[0:2] and changed[4:] == initial[4:]
    left,right = flip(s,e,f,0),flip(t,other,g,0)
    revealed = [int(left.state.vector[323]),int(right.state.vector[323])]
    assert revealed == [initial[0],changed[0]] and revealed[0]!=revealed[1]
    write(HERE/"RESULT.json",dict(original_seed=10,original_file_sha256=sha(evidence),actual_cells=known,
          original_instances=[x["instance"] for x in originals],new_prediction=initial,
          collision=dict(swapped=[0,1],identical_earlier_dimensions=len(g.state.vector),
              identical_actions=len(g.supported_actions),after_same_first_flip=revealed),
          repaired=recovered,scope="Original physical faces at seed 10. The ten fixed campaign routes and their five matched pairs each are simulator branches."))
    print(len(known),"actual faces,",len(recovered),"formerly blocked tables completed, hidden swap detected")


if __name__ == "__main__":
    verify()
