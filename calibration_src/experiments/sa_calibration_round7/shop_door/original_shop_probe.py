"""Check the policy input against an archived original Courier purchase."""

import gzip
from hashlib import sha256
import json
from pathlib import Path

from ..background_native import shop_evidence
from ..late_shops.courier.natural.independent import predict
from ..late_shops.courier.training.process import UNKNOWN, decode, pre_key
from ..seven_runner.policy_replay import PolicyReplay
from . import treasure_map_edition
from .original_shop import OriginalPurchaseRequired


NATURAL = Path(__file__).resolve().parents[1] / "late_shops/courier/natural"
ENGINE_STEPS = 100


def load_capture(directory, filename):
    manifest = json.loads((directory / "MANIFEST.json").read_text())
    data = gzip.decompress((directory / f"{filename}.gz").read_bytes())
    if sha256(data).hexdigest() != manifest[filename]["uncompressed_sha256"]:
        raise ValueError(f"Changed original evidence: {filename}")
    return json.loads(data)


def capture_frame(snapshot):
    packet = json.dumps(snapshot["raw"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert sha256(packet.encode()).hexdigest() == snapshot["raw_hash"]
    return dict(session=snapshot["session"], sequence=snapshot["sequence"],
                raw_hash=snapshot["raw_hash"], engine_steps=ENGINE_STEPS)


def original_actions(raw, frame, replay):
    game = raw["game_state"]
    assert raw["ready_for_command"] and game["screen_type"] == frame.page == "SHOP_SCREEN"
    assert raw["available_commands"] and "choose" in raw["available_commands"]
    assert frame.state.vector[2] == game["gold"]
    shown = shop_evidence.model_shelf(frame, replay.env.engine)
    assert shown is not None
    view = game["screen_state"]
    offers = [dict(kind="purge", id="purge", name="purge", price=view["purge_cost"], upgrades=0,
                   store_slot=13)] if view["purge_available"] else []
    for kind in ("cards", "relics", "potions"):
        for row in view[kind]:
            offers.append(dict(kind=kind, id=row["id"], name=row["name"], price=row["price"],
                               upgrades=row.get("upgrades", 0), instance=row.get("uuid")))
    assert shop_evidence.check_stock(offers, shown, replay.env.engine)
    affordable = [item for item in offers if item["price"] <= game["gold"]]
    assert list(map(shop_evidence.label, game["choice_list"])) == [
        shop_evidence.label(item["name"]) for item in affordable
    ]
    action_objects = {}
    for index, item in enumerate(affordable):
        action = shop_evidence.bind_merchandise(item, replay.env.engine, shown)
        assert action is not None and action not in action_objects, item
        action_objects[action] = dict(command=f"choose {index}", slot=shown[action - 110][0], **{
            key: item[key] for key in ("kind", "id", "price", "upgrades")
        })
    assert "potion" in raw["available_commands"] and "leave" in raw["available_commands"]
    for slot, potion in enumerate(game["potions"]):
        if potion["can_discard"]:
            action_objects[105 + slot] = dict(command=f"potion discard {slot}", slot=slot, id=potion["id"])
        assert not potion["can_use"]
    action_objects[178] = dict(command="leave")
    assert set(action_objects) == set(replay.env.action_masks().nonzero()[0])
    return action_objects


def duplicate_offer_control(raw, frame, replay):
    """A same-name offer is not sufficient to pick a physical card."""
    shown = shop_evidence.model_shelf(frame, replay.env.engine)
    source = raw["game_state"]["screen_state"]["cards"][0]
    item = dict(kind="cards", id=source["id"], name=source["name"], price=source["price"],
                upgrades=source["upgrades"])
    first, second = 1, 2
    assert shown[first][0] == 0 and shown[second][0] == 1
    duplicate = shown.copy()
    duplicate[second] = (1, shown[first][1])
    assert shop_evidence.bind_merchandise(item, replay.env.engine, duplicate) is None
    assert [shop_evidence.bind_merchandise(dict(item, store_slot=slot), replay.env.engine, duplicate)
            for slot in (0, 1)] == [111, 112]
    return dict(ambiguous_name_rejected=True, physical_slots=[0, 1], distinct_actions=[111, 112])


def main():
    evidence = NATURAL / "confirmed_recording"
    arrived = load_capture(evidence, "ARRIVED.json")
    source = load_capture(evidence, "BEFORE.jsonl")
    first_source = load_capture(NATURAL / "first_recording", "BEFORE.jsonl")
    first_arrived = load_capture(NATURAL / "first_recording", "ARRIVED.json")
    first, second = capture_frame(first_arrived["before"]), capture_frame(arrived["before"])
    assert pre_key(first_source) == pre_key(source) and first_source["global_rng"] != source["global_rng"]
    proof = json.loads((NATURAL / "NATURAL.json").read_text())
    assert source == proof["prospective"]["before"]
    route = [row["public"] for row in proof["physical_controls"][:-1] if not row["ui_ack"]]
    controls, original_post = arrived["before"]["raw"], arrived["after"]["raw"]["game_state"]
    aid = 111
    trials = {}
    for label, entries in (
        ("matching", [{"frame": second, "process": source}]),
        ("missing", []),
        ("expired", [{"frame": dict(second, sequence=second["sequence"] - 1), "process": source}]),
        ("wrong_run_same_seed", [{"frame": first, "process": source}]),
        ("wrong_shop", [{"frame": second, "process": dict(source, floor=source["floor"] + 1)}]),
    ):
        replay = PolicyReplay(treasure_map_edition)
        obs, info = replay.env.reset(seed=int(source["seed"]),
                                     options=dict(original_frame=second, original_sources=entries))
        frame = replay.receive(obs, info, "reset")
        for action in route:
            frame, _ = replay.step(frame, action)
        assert frame.engine_steps == ENGINE_STEPS
        packet = replay.observations[frame.frame_id]
        shelf = original_actions(controls, replay.policy_frame(frame), replay)
        assert len(shelf) == 16
        for action, item in shelf.items():
            if item["command"].startswith("choose "):
                assert packet["action_objects"][action]["choice_row"] == item["slot"]
        assert shelf[aid]["command"] == arrived["command"] and shelf[aid]["id"] == "Skewer"
        assert shelf[aid]["slot"] == 0 and shelf[aid]["price"] == 71
        process = tuple(packet["state"][3430:3439])
        result = dict(process_source=packet["process_source"], process_vector=process,
                      legal_actions=sorted(shelf), original_command=shelf[aid]["command"],
                      original_settlement_actions=replay.env.info()["original_settlement_actions"])
        if label == "matching":
            duplicate = duplicate_offer_control(controls, replay.policy_frame(frame), replay)
            assert result["process_source"] == "recorded_original"
            assert decode(process)[0] == tuple(map(int, source["global_rng"]))
            expected = predict(source)
            post, _ = replay.step(frame, aid)
            bought = replay.env.session.process_record()["purchases"][-1]
            original_card = original_post["screen_state"]["cards"][0]
            assert (expected["item"], expected["price"], expected["settled_gold"]) == (
                original_card["id"], original_card["price"], original_post["gold"]
            ) == (bought["replacement"], bought["new_price"], bought["settled_gold"])
            assert original_post["gold"] == post.state.vector[2]
            assert replay.env.info()["process_source"] == "unknown"
            result.update(replacement=bought["replacement"], replacement_price=bought["new_price"],
                          balance=bought["settled_gold"], prior_frame_consumed=True)
        else:
            assert result["process_source"] == "unknown" and process == UNKNOWN
            try:
                replay.env.step(aid)
            except OriginalPurchaseRequired as error:
                assert error.slot == 0 and replay.env.frame == frame and not replay.env.session.process_record()["purchases"]
            else:
                raise AssertionError("Unknown source allowed exact shop settlement")
        trials[label] = result
    print(json.dumps(dict(seed=source["seed"], prefix=len(route), frame=second,
                          signature=treasure_map_edition.interface_signature().metadata(),
                          original_actions=shelf, duplicate_offer_control=duplicate, cases=trials), indent=2))


if __name__ == "__main__":
    main()
