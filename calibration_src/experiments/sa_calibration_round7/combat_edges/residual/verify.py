"""Compare old first-failure positions, replay every offer branch, and continue to an endpoint."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from random import Random

from experiments.sa_calibration_round7 import episode
from experiments.sa_calibration_round7.oracles import extended
from experiments.sa_calibration_round7.death_family.verify import deep, step, to
from .. import candidate as baseline, survey
from . import candidate, retail, session

HERE = Path(__file__).resolve().parent


def cases():
    prior = survey.read(HERE.parent / "RESULT.json")
    first = survey.read(HERE.parent / "SURVEY.json")["rows"]
    last = survey.read(HERE / "SURVEY.json")["rows"]
    failed = {
        r["seed"]: r
        for r in first + last
        if r["status"] == "still_empty" and r["seed"] not in prior["restored"]
    }
    manifests = (
        survey.read(HERE.parent / "CASES.json")["rows"]
        + survey.read(HERE / "CASES.json")["rows"]
    )
    return [
        dict(row, tags=failed[row["seed"]]["tags"])
        for row in manifests
        if row["seed"] in failed
    ]


def hand(f):
    v = f.state.vector
    return [tuple(int(x) for x in v[i : i + 3]) for i in range(1253, 1313, 6) if v[i]]


def witness(e):
    return session.old.r3.ordinary.observer().inspect(e._source._env)


def next_step(row):
    seed = row["seed"]
    actions = row["actions"]
    tags = row["tags"]
    _, _, old = to(baseline, seed, actions)
    e, owner, before = to(candidate, seed, actions[:-1])
    f = step(owner, before, actions[-1])
    ids = deep.allowed(f)
    w = witness(e)
    v = f.state.vector
    assert (
        old.action_gaps == ("death_boundary_unknown",) and not deep.allowed(old) and ids
    )
    assert ids == sorted(b.policy_id for b in e._source._current.bindings)
    data = dict(
        seed=seed,
        floor=int(v[3]),
        prior_action=actions[-1],
        old=episode.snapshot(old),
        new=episode.snapshot(f),
        roster=[a["id"] for a in w["rows"]],
    )
    if tags == ["other"]:
        kind = session.TYPES[before.state.vector[17 + actions[-1] - 70]]
        assert ids == ([110, 111, 112] if kind == "COLORLESS" else [110, 111, 112, 177])
        data.update(
            kind="potion_" + kind,
            offer=[int(v[323 + i * 6]) for i in range(3)],
            branches=[],
        )
        for j, aid in enumerate(ids):
            if j:
                e, owner, f = to(candidate, seed, actions)
            pre = hand(f)
            post = step(owner, f, aid)
            new = hand(post)
            expected = Counter(x[:2] for x in pre)
            new_id = None
            if aid != 177:
                new_id = data["offer"][aid - 110]
                appended = new[len(pre) :]
                assert (
                    len(appended) == 1
                    and appended[0][0] == new_id
                    and appended[0][2] == 0
                ), (seed, aid, pre, new)
                expected[appended[0][:2]] += 1
            assert (
                expected == Counter(x[:2] for x in new)
                and post.state.vector[901] == f.state.vector[901]
            )
            assert not extended.audit_frame(post) and not extended.audit_transition(
                f, aid, post
            )
            data["branches"].append(
                dict(
                    action=aid,
                    generated=new_id,
                    hand_after=new,
                    next=episode.snapshot(post),
                )
            )
        return data
    dead = next(j for j, x in enumerate(w["rows"]) if not x["targetable"])
    offset = 993 + 52 * dead
    assert not any(10 <= a < 60 and a // 10 - 1 == dead for a in ids)
    if "fungal_corpse" in tags:
        assert before.state.vector[offset + 1] > 0 and not v[offset + 1]
        assert v[session.VULN] == before.state.vector[session.VULN] + 2
        data.update(
            kind="spore",
            vulnerable=[int(before.state.vector[session.VULN]), int(v[session.VULN])],
        )
    elif "corpse_block" in tags:
        assert old.state.vector[offset + 3] == 10 and v[offset + 3] == 0
        assert (
            before.state.vector[offset + session.old.STATUS["CURL_UP"]]
            == v[offset + session.old.STATUS["CURL_UP"]]
            == 10
        )
        data.update(kind="lethal_curl", old_corpse_block=10, corrected_block=0)
    else:
        assert w["rows"][dead]["powers"]["REGEN"] > 0
        data.update(kind="regenerating_sentry")
    aid = (
        1
        if data["kind"] == "lethal_curl"
        else next((a for a in ids if 10 <= a < 60), 170)
    )
    g = step(owner, f, aid)
    post = witness(e)
    assert not extended.audit_frame(g) and not extended.audit_transition(f, aid, g)
    if g.state.vector[7] and g.state.vector[3] == v[3]:
        assert post["rows"][dead]["hp"] == 0
    if data["kind"] == "lethal_curl":
        assert g.state.vector[offset + 3] == 0
        assert g.state.vector[
            offset + session.old.STATUS["CURL_UP"]
        ] == 10 and deep.allowed(g) == [110, 111, 112]
    if (
        data["kind"] == "spore"
        and g.state.vector[7]
        and g.state.vector[3:6] == v[3:6]
        and g.state.vector[902] == v[902]
    ):
        assert g.state.vector[offset + session.SPORE] == v[offset + session.SPORE] == 2
    data.update(
        dead_slot=dead,
        chosen=aid,
        all_hp_before=[a["hp"] for a in w["rows"]],
        all_hp_after=[a["hp"] for a in post["rows"]],
        next=episode.snapshot(g),
    )
    return data


def follow(row):
    seed = row["seed"]
    rng = Random(seed + 8384)
    visits = Counter()
    actions = []
    e = candidate.make_engine()
    s = candidate.make_session(e)
    f = s.reset(seed, ascension=20, final_act=True)
    core = e._source._env
    for aid in row["actions"]:
        episode.select(f, deep.allowed(f), rng, row["strategy"], visits)
        f = step(s, f, aid)
    first = None
    scenes = set()
    terminal = None
    while True:
        scenes.add(episode.scene(f))
        normalized = replace(f, state=replace(f.state, vector=f.state.vector[:3118]))
        reason = episode.endpoint(
            normalized, core, cap_reached=len(row["actions"]) + len(actions) >= 2000
        )
        if reason:
            if reason == "terminal":
                assert terminal and terminal.terminated
                reason = terminal.stage
            break
        aid = episode.select(f, deep.allowed(f), rng, row["strategy"], visits)
        raw = e._source._current
        tick = core.steps
        values = raw.raw_base[:32]
        legal = sum(raw.backend_mask)
        g = step(s, f, aid)
        actions.append(aid)
        diff = extended.audit_frame(g) + extended.audit_transition(f, aid, g)
        if diff and first is None:
            first = dict(index=len(actions), findings=diff)
        if core.done or values[4] == 3 and g.state.vector[4] == 4:
            terminal = episode.terminal_or_act_change(
                core, values, tick, legal, e._source._backend
            )
        f = g
    return dict(
        seed=seed,
        end=reason,
        floor=int(core.floor),
        after_prefix=actions,
        scenes=sorted(scenes),
        remaining=episode.snapshot(f),
        first_semantic=first,
    )


def run():
    rows = cases()
    assert len(rows) == 21
    first = survey.read(HERE.parent / "CASES.json")["rows"]
    extra = survey.read(HERE / "CASES.json")["rows"]
    replay = survey.survey(candidate.__name__, {"rows": first + extra})
    replay["interface_sha256"] = candidate.interface_signature().state_sha256
    survey.write(HERE / "REPLAY154.json", replay)
    with ProcessPoolExecutor(2) as pool:
        checked = list(pool.map(next_step, rows, chunksize=1))
        continuing = list(pool.map(follow, rows, chunksize=1))
    assert len(replay["rows"]) == 154 and all(
        r["status"] == "restored_before_candidate" for r in replay["rows"]
    )
    for group, source in (
        (replay["rows"][:72], HERE.parent / "SURVEY.json"),
        (replay["rows"][72:], HERE / "SURVEY.json"),
    ):
        previous = {r["seed"]: r for r in survey.read(source)["rows"]}
        for r in group:
            old = previous[r["seed"]]
            if old["status"] == "restored_before_candidate":
                assert old["result"]["legal"] == r["result"]["legal"]
    prior_split = {
        r["seed"]: r["before"]["legal"]
        for r in survey.read(HERE.parent / "RESULT.json")["next_inputs"]
    }
    assert all(
        r["result"]["legal"] == prior_split[r["seed"]]
        for r in replay["rows"]
        if r["seed"] in prior_split
    )
    return dict(
        interface=candidate.interface_signature().metadata(),
        old_positions_playable=len(replay["rows"]),
        complete_new_action_sets=sum(r["new"]["complete"] for r in checked),
        repaired=checked,
        true_game_spores=retail.mixed(),
        true_game_offers=retail.offers(),
        retail=retail.rules(),
        continuations=continuing,
        natural=dict(Counter(r["end"] for r in continuing)),
        sha256={p.name: survey.sha(p) for p in sorted(HERE.glob("*.py"))},
        replay_sha256=survey.sha(HERE / "REPLAY154.json"),
    )


if __name__ == "__main__":
    out = run()
    survey.write(HERE / "RESULT.json", out)
    print(
        out["old_positions_playable"], out["complete_new_action_sets"], out["natural"]
    )
