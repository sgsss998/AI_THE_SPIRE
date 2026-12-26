"""Paired games with the same real player decisions and a single private simulator intervention."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from experiments.action193_grid import CompactPolicySession as Engine
from experiments.compact_frontier193 import make_session
from experiments.episode_outcomes193.rollout import check
from experiments.policy_event_integration.session import load_extension

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build/BUILD.json"
PIN = "62f0f1f4c2fb1ce92793e12267f2b7175455c8e23811513dad8fea21e3f6377f"
PATHS = {1: (110,111,171,110), 22: (110,113,110,110), 23: (110,111,110,110)}

def changed(a,b):
    return [i for i,(x,y) in enumerate(zip(a,b,strict=True)) if x != y]

class Runner:
    def __init__(self, seed, factory, engine_factory):
        self.backing = engine_factory()
        self.session = factory(self.backing)
        self.frame = self.session.reset(seed)
        self.core = self.backing._source._env

    def step(self, action):
        f = self.frame
        check(f.supported_actions[action], f"Unsupported test action {action} on {f.page}")
        self.frame = self.session.step(action,frame_id=f.frame_id,action_version=f.action_version)

    def surface(self):
        f = self.frame
        check(len(f.state.vector) == 3118 and len(f.supported_actions) == 193, "Interface shape changed")
        return (f.state.vector, f.supported_actions, f.policy_mask, self.session.real_action_mask(frame_id=f.frame_id),
                f.page, f.done, f.engine_steps, f.action_gaps, f.state.state_version, f.action_version)

    def kernel_now(self):
        # Fresh read prevents cached identical policy frames from concealing a pre-decision leak.
        packet = self.backing._source._probe.inspect_env(self.core)
        return list(packet["base1761"]), list(packet["mask146"])

def verify_pair(pair):
    a,b = pair
    check(a.kernel_now() == b.kernel_now(), "Fresh public kernel observation leaks the intervention")
    check(a.surface() == b.surface(), "Full policy observation, actions or phase leak the intervention")

def both(pair, action):
    for game in pair:
        game.step(action)

def before_digest(game):
    return sha256(json.dumps(game.surface(),separators=(",",":")).encode()).hexdigest()

def draw_case(seed, probe, factory, engine_factory):
    pair = [Runner(seed,factory,engine_factory), Runner(seed,factory,engine_factory)]
    for a in PATHS[seed]:
        both(pair,a)
    p,q = pair
    verify_pair(pair)
    check(p.frame.state.vector[1253] == 103 and not p.frame.done, "Expected first displayed card Defend_G")
    probe.swap_unseen_draws(q.core)
    verify_pair(pair)
    energy = p.backing._source._current.state.blocks["player"][0]["energy"]
    # A normal Defend forces both encoders to reconstruct the next decision without drawing.
    both(pair,0)
    verify_pair(pair)
    check(p.backing._source._current.state.blocks["player"][0]["energy"] == energy-1, "No real Defend")
    prior = before_digest(p)
    both(pair,170)
    values = [g.frame.state.vector for g in pair]
    hands = [[v[i] for i in range(1253,1313,6) if v[i]] for v in values]
    check(all(len(h)==5 for h in hands) and Counter(hands[0]) != Counter(hands[1]),
          "Draw did not reveal different five-card hands")
    return dict(seed=seed,path=list(PATHS[seed]),same_after_defend=prior,
                differing_after_draw=changed(*values),hand_ids_plus_one=hands)

def potion_case(advance, probe, factory, engine_factory):
    pair = [Runner(1,factory,engine_factory),Runner(1,factory,engine_factory)]
    p,q = pair
    verify_pair(pair)
    probe.advance_potion_rng(q.core,advance)
    verify_pair(pair)
    both(pair,110)
    verify_pair(pair)
    prior = before_digest(p)
    both(pair,111)
    check(p.frame.page == q.frame.page == "NEOW_POTION_REWARD", "Wrong revealed reward page")
    values = [g.frame.state.vector for g in pair]
    differences = changed(*values)
    check(bool(differences) and set(differences) <= {323,329,335}, "Unexpected public quantity changed at reveal")
    check(p.surface()[1:] == q.surface()[1:], "Potion identities changed unrelated controls or clock")
    return dict(seed=1,advanced_rng_calls=advance,same_at_public_offer=prior,
                differing_at_reveal=differences,potion_ids_plus_one=[[v[i] for i in (323,329,335)] for v in values])

def verify(factory=make_session, engine_factory=Engine):
    probe = load_extension(BUILD,PIN)
    return dict(draw=[draw_case(seed,probe,factory,engine_factory) for seed in PATHS],
                potions=[potion_case(n,probe,factory,engine_factory) for n in (1,4,12)],
                scope="Simulator twin test. No public knowledge of draw order in these first-turn rooms. No weights.",
                interface_widths=[3118,193],probe_manifest_sha256=PIN,training_eligible=False)

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    result=verify()
    if args.output:
        args.output.write_text(json.dumps(result,indent=2)+"\n")
    print("hidden draw cases:",len(result["draw"]), "hidden reward cases:",len(result["potions"]))

