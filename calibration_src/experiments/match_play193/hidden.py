"""A twin game with two unseen cells exchanged must be indistinguishable until a player reveals one."""
from pathlib import Path
from experiments.policy_event_integration.session import load_extension
from experiments.match_play193.retail_pair import read, step

BUILD = Path(__file__).resolve().parent/"build/BUILD.json"
PIN = "1796303eff53858a4bd77b7c3b52cda0599f3166a39393ba9e5e4cc2f9bc8c86"


def verify(engine_factory, wrap):
    probe = load_extension(BUILD, PIN)
    e1, e2 = engine_factory(), engine_factory()
    s1, s2 = wrap(e1), wrap(e2)
    a, b = s1.reset(10), s2.reset(10)
    data = read(BUILD.parents[2]/"compact_silent_a20/choice_receipts/DIAGNOSTIC.json")
    row = next(r for r in data["runs"] if r["seed"] == 10)
    for aid in (*row["actions"],110,110):
        a,b = step(s1,a,aid),step(s2,b,aid)
    probe.swap_unseen(e2._source._env, 0, 1)
    # Check fresh observations from the two kernels immediately after the intervention.
    assert tuple(e1._source._env.observe()) == tuple(e2._source._env.observe())
    pages = []
    for aid in (114,115):
        a,b = step(s1,a,aid),step(s2,b,aid)
        assert a.state.vector == b.state.vector and a.supported_actions == b.supported_actions
        assert a.policy_mask == b.policy_mask and a.page == b.page and a.engine_steps == b.engine_steps
        pages.append(a.page)
    a,b = step(s1,a,110),step(s2,b,110)
    changed = [i for i,(x,y) in enumerate(zip(a.state.vector,b.state.vector,strict=True)) if x != y]
    assert changed == [323] and a.supported_actions == b.supported_actions and a.policy_mask == b.policy_mask
    try:
        probe.swap_unseen(e2._source._env, 0, 1)
    except ValueError:
        pass
    else:
        raise AssertionError("Fixture accepted a previously revealed card")
    return dict(seed=10, swapped_previously_unseen=[0,1], unrelated_actions=[114,115],
                full_equal_cells_per_new_decision=len(a.state.vector), full_equal_actions=len(a.supported_actions),
                reveal_action=110, changed_cells_at_reveal=changed, source_sha256=PIN, checks=pages)
