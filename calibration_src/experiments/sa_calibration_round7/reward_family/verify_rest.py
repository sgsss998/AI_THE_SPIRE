"""Play the recorded campfire from the opening for each original card, skip and bottle choice."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump, JAR, RETAIL
from experiments.sa_calibration_round6.reference import read, sha, write
from .. import city_rewards
from ..event_results.session import deck
from ..grids.verify import step

HERE = Path(__file__).resolve().parent
ROUTE = HERE.parent / "deep_state/gremlin_summons/NATURAL.json"


def branch(job):
    drop, choice = job
    route = read(ROUTE)
    engine = city_rewards.make_engine()
    session = city_rewards.make_session(engine)
    frame = session.reset(route["seed"], ascension=20, final_act=True)
    for action in route["actions"][:-1]:
        frame = step(session, frame, action)
    before = frame.state.vector
    frame = step(session, frame, route["actions"][-1])
    assert frame.page == "CARD_REWARD" and before[:4] == (33, 66, 386, 25)
    faces = tuple((int(frame.state.vector[j+1]), int(frame.state.vector[j+2])) for j in (322, 328, 334))
    assert faces == ((106, 0), (160, 0), (254, 0))
    if drop:
        frame = step(session, frame, 105)
        assert frame.page == "CARD_REWARD"
    frame = step(session, frame, choice)
    assert frame.page == "REST_COMPLETE"
    expected = deck(before) + (() if choice == 177 else (faces[choice-110],))
    frame = step(session, frame, 171)
    after = frame.state.vector
    assert after[6] == 5 and after[:4] == (52, 66, 386, 25) and deck(after) == expected
    assert after[17:22] == ((0, *before[18:22]) if drop else before[17:22])
    return dict(drop=drop, choice=choice, picked=None if choice == 177 else faces[choice-110],
                remaining_belt=after[17:19], cards=len(expected), hp=after[0], gold=after[2], map=True)


def main():
    assert sha(JAR) == RETAIL
    raw = dump(("vfx.campfire.CampfireSleepEffect#update",))
    lines = next(iter(raw["vfx.campfire.CampfireSleepEffect"].values()))
    evidence = [line for line in lines if any(x in line for x in ("Dream Catcher", "getRewardCards", "CardRewardScreen.open", "RoomPhase.COMPLETE"))]
    assert all(any(fragment in line for line in evidence) for fragment in ("getRewardCards", "CardRewardScreen.open", "RoomPhase.COMPLETE"))
    with ProcessPoolExecutor(2) as pool:
        cases = list(pool.map(branch, ((d, a) for d in (False, True) for a in (110,111,112,177))))
    write(HERE/"REST_RECEIPTS.json", dict(game_jar=RETAIL, signature=city_rewards.interface_signature().state_sha256,
        route_sha256=sha(ROUTE), original=evidence, seed=read(ROUTE)["seed"], cases=cases))
    print(f"{len(cases)} campfire decisions returned to the map")


if __name__ == "__main__":
    main()
