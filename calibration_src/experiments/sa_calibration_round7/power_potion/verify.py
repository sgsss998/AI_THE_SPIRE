"""Check a power potion's three faces, four actions and each resulting hand."""
from hashlib import sha256
import json
from pathlib import Path

from experiments.ordinary_reward_hooks193.audit import JAR, RETAIL, dump
from experiments.sa_calibration_round5.reference import sha, write
from experiments.sa_calibration_round5.replay import original_inputs
from .. import physical_rewards as edition
from ..combat_edges.residual.retail import captures
from ..shop.verify import combat_card_offer, view
from ..wall.verify import step

HERE = Path(__file__).resolve().parent


def replay_to_offer(trail, journal):
    engine = edition.make_engine()
    session = edition.make_session(engine)
    frame = session.reset(trail["seed"])
    for original, model in zip(journal, trail["rows"], strict=True):
        assert original["index"] == model["index"]
        if original["before"]["sequence"] == 324:
            assert original["command"] == "skip"
            return engine, session, frame, original
        if model["status"] == "executed":
            frame = step(session, frame, model["public_action"])
            for _, action in model.get("incidental_actions", []):
                frame = step(session, frame, action)
    raise AssertionError("Missing the archived power potion")


def verify():
    interface = edition.interface_signature().metadata()
    path = HERE.parent / "retail" / interface["state_sha256"] / "r4-natural.json"
    trail = json.loads(path.read_bytes())
    journal = original_inputs()
    caps, receipts = captures("compact_native_sa_round4_unseeded_001", (323,324,325))
    bridge, native = caps[324]
    game = bridge["raw"]["game_state"]
    cards = game["screen_state"]["cards"]
    assert [c["type"] for c in cards] == ["POWER"] * 3
    assert caps[323][0]["raw"]["game_state"]["potions"][0]["id"] == "PowerPotion"
    assert game["potions"][0]["id"] == "Potion Slot"
    physical = native.payload["independent_legal_actions"]
    assert physical["status"] == "complete" and not physical["unknown_domains"]
    buttons = physical["semantic_actions"]
    assert [x.get("object_uuid") for x in buttons[:3]] == [c["uuid"] for c in cards]
    assert [(x["type"],x.get("choice_index")) for x in buttons] == [("choose",0),("choose",1),("choose",2),("cancel",None)]
    original_rules = dump(("actions.unique.DiscoveryAction#update", "potions.PowerPotion#use"))
    method = next(rows for name, rows in original_rules["actions.unique.DiscoveryAction"].items() if name.startswith("update("))
    text = "\n".join(method)
    assert sha(JAR) == RETAIL and "makeStatEquivalentCopy" in text and "setCostForTurn" in text
    observed_hand = [view.card(c) for c in caps[325][0]["raw"]["game_state"]["combat_state"]["hand"]]
    branches = []
    for action in (110,111,112,177):
        engine, session, frame, original = replay_to_offer(trail, journal)
        assert original["before"]["raw"]["game_state"]["floor"] == game["floor"] == 16
        faces = combat_card_offer(frame, engine, original["before"])
        assert faces == [view.card(c) for c in cards] and faces
        assert [i for i, valid in enumerate(frame.supported_actions) if valid] == [110,111,112,177]
        before = view.model(frame, engine)
        result = step(session, frame, action)
        after = view.model(result, engine)
        assert result.state.vector[:6] == frame.state.vector[:6] and not result.done
        assert result.state.vector[706:898] == frame.state.vector[706:898]
        selected = None if action == 177 else faces[action-110]
        assert after["hand"] == before["hand"] + ([] if selected is None else [selected])
        if selected:
            assert after["hand_cost_playable_target"][-1][0] == 0
        else:
            assert after["hand"] == observed_hand
        branches.append(dict(action=action, selected=selected, after_hand=after["hand"], real_player_chose=action==177,
                             new_card_cost=None if selected is None else after["hand_cost_playable_target"][-1][0]))
    write(HERE/"RESULT.json",dict(edition=interface, seed=trail["seed"], floor=game["floor"], actual_inputs=[320,321],
          native_game_sha256=RETAIL, native_method_sha256=sha256(text.encode()).hexdigest(), receipts=receipts,
          native_offer=[dict(uuid=c["uuid"],name=c["id"],cost=c["cost"]) for c in cards],
          public_faces=faces, public_actions=[110,111,112,177], branches=branches,
          scope="Offer, menu and skipped hand observed in the original game. Three pickups replayed in the simulator against the original rules."))
    print("Three original cards and all four controls matched; each pickup and the original skip checked.")


if __name__ == "__main__":
    verify()
