"""Two identical published positions differ only in whether the tail can revive the player."""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from importlib import import_module
import sqlite3
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL
from ..death_family.verify import to, step
from ..death_family.thief_rewards.observation.build import build
from .. import campaign, targeted_hand_and_cage as old
from . import session as flags

HERE = Path(__file__).resolve().parent
SEED = 2274490074875691846


def route():
    with sqlite3.connect(campaign.RUNS/"discovery-strong-1000-v36/progress.sqlite3") as db:
        row = next(r for (item,) in db.execute("select data from episodes") if (r:=json.loads(item))["seed"]==SEED)
    return row["actions"]


def pair(module, fixture, actions, charge):
    engine, session, frame = to(module, SEED, actions[:-2])
    fixture.set_charge(engine._source._env, charge)
    frame = step(session, frame, actions[-2])
    assert frame.state.vector[:3] == (4,66,115) and frame.supported_actions[110]
    following = step(session, frame, 110)
    return frame, following, tuple(map(int,engine._source._env.observe()[:3]))


def verify(module):
    actions = route()
    assert actions[-1] == 110
    with TemporaryDirectory() as folder:
        fixture = build(folder, HERE/"pair.cpp", "_r7_tail_test_pair")
        results = {}
        for label, edition in (("old",old), ("new",module)):
            one, two = (pair(edition, fixture, actions, charge) for charge in (True,False))
            a, b = one[0], two[0]
            changes = [i for i,(x,y) in enumerate(zip(a.state.vector,b.state.vector)) if x!=y]
            assert a.supported_actions == b.supported_actions and a.policy_mask == b.policy_mask
            assert changes == ([] if label=="old" else [2771])
            assert one[2][:2] == (33,66) and two[2][:2] == (0,66)
            assert not one[1].done and two[1].done
            results[label] = dict(state_width=len(a.state.vector), action_width=len(a.supported_actions),
                different_fields=changes, same_legal_actions=True, action=110,
                flags=[f.state.vector[2770:2775] for f in (a,b)],
                after=[dict(page=f.page,done=f.done,resources=observed) for _,f,observed in (one,two)])
    names = ("relics.LizardTail", "characters.AbstractPlayer")
    native = dump(names)
    trigger = native[names[0]]["onTrigger()V"]
    damage = native[names[1]]["damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V"]
    counter = native[names[0]]["setCounter(I)V"]
    assert any("setCounter" in x for x in trigger) and any("heal" in x for x in trigger)
    assert any("usedUp" in x for x in counter) and any("BIPUSH -2" in x for x in trigger)
    assert any("Lizard Tail" in x for x in damage) or any("LizardTail" in x for x in damage)
    campaign.write(HERE/"RESULT.json", dict(seed=SEED,actions=actions,source_game_sha256=RETAIL,
        native_methods={name:sha256("\n".join(body).encode()).hexdigest() for name,body in (("onTrigger",trigger),("setCounter",counter),("damage",damage))},
        evidence=results, candidate=module.interface_signature().state_sha256))


if __name__ == "__main__":
    import sys
    verify(import_module(sys.argv[1]))
