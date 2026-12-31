"""Reach each previously incomplete ordinary reward and execute its missing physical slot."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from experiments.sa_calibration_round6.reference import read, sha, write
from .. import belt_and_hand
from ..grids.verify import step
from .belt_survey import HERE, permissions
from . import ordinary_belt


def branch(job):
    seed, actions, witness, aid = job
    engine = belt_and_hand.make_engine()
    session = belt_and_hand.make_session(engine)
    f = session.reset(seed, ascension=20, final_act=True)
    for a in actions:
        f = step(session, f, a)
    assert (f.page, f.state.vector[3]) == (witness["page"], witness["floor"])
    assert isinstance(engine._inner.delegate._reward, ordinary_belt.OrdinaryBelt)
    b = f.state.vector
    shown = {i for i, enabled in enumerate(f.supported_actions) if enabled}
    assert shown == permissions(f) and f.policy_mask == f.supported_actions and not f.action_gaps
    f = step(session, f, aid)
    w = f.state.vector
    assert f.page == witness["page"] and b[2:16] == w[2:16] and b[22:322] == w[22:322]
    if f.page == "CARD_REWARD":
        assert b[322:706] == w[322:706]
        f = step(session, f, 177)
    f = step(session, f, 171)
    assert f.state.vector[6] == 5 and f.state.vector[:3] == w[:3] and f.state.vector[16:22] == w[16:22]
    return dict(seed=seed, step=len(actions), page=witness["page"], floor=int(b[3]), action=aid,
                original_belt=b[17:19], after_belt=w[17:19], hp_before=b[:2], hp_after=w[:2], exited=True)


def main():
    survey = read(HERE/"BELT_SURVEY.json")
    source = HERE.parent/"runs"/survey["source"]
    jobs = {r["seed"]: r for p in sorted(source.glob("shard-*.gz")) for r in map(json.loads, gzip.open(p,"rt"))}
    selected = [(g["seed"],x) for g in survey["cases"] for x in g["rows"] if x["owner"]=="experiments.reward_discard193.session.DiscardReward"]
    cases = [(s,jobs[s]["actions"][:x["index"]],x,a) for s,x in selected for a in x["missing"]]
    with ProcessPoolExecutor(3) as pool:
        checks = list(pool.map(branch, cases, chunksize=3))
    write(HERE/"BELT_RECEIPTS.json",dict(signature=belt_and_hand.interface_signature().state_sha256,
        source=sha(HERE/"BELT_SURVEY.json"), physical_menus=len(selected), actions=dict(Counter(x["action"] for x in checks)), cases=checks))
    print(len(selected), len(checks), dict(Counter(x["action"] for x in checks)))


if __name__ == "__main__":
    main()
