"""Check one policy-selected offer through the existing original-game bridge."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from threading import Event
from time import time

from ..late_shops.courier.natural import run
from ..seven_runner.policy_replay import PolicyReplay
from . import treasure_map_edition
from .original_shop_live_peer import source
from .original_shop_probe import capture_frame, NATURAL, original_actions


def write(path, payload):
    pending = path.with_suffix(".partial")
    pending.write_text(json.dumps(payload, indent=2))
    pending.replace(path)


def choose(destination, stop):
    proof = json.loads((NATURAL / "NATURAL.json").read_text())
    route = [row["public"] for row in proof["physical_controls"][:-1] if not row["ui_ack"]]
    replay = PolicyReplay(treasure_map_edition)
    obs, info = replay.env.reset(seed=int(proof["prospective"]["before"]["seed"]),
                                 options={"original_sources": ()})
    frame = replay.receive(obs, info, "reset")
    for action in route:
        frame, _ = replay.step(frame, action)
    path = destination / "SHOP_REQUEST.json"
    while not path.exists():
        if stop.wait(.05):
            return
    snapshot = json.loads(path.read_text())
    identities = original_actions(snapshot["raw"], replay.policy_frame(frame), replay)
    action = 111
    target = identities[action]
    assert target["slot"] == 0 and target["id"] == "Skewer" and target["price"] == 71
    info = replay.env.info()
    assert info["process_source"] == "unknown" and info["original_settlement_actions"][action] == 0
    write(destination / "SHOP_RESPONSE.json", dict(frame=capture_frame(snapshot),
          action=action, target=target, options=identities, process_source=info["process_source"],
          signature=treasure_map_edition.interface_signature().metadata(), recorded_at=time()))


def verify_receipt(destination):
    response = json.loads((destination / "SHOP_RESPONSE.json").read_text())
    arrived = json.loads((destination / "ARRIVED.json").read_text())
    commands = [json.loads(row) for row in (destination / "wire.jsonl").read_text().splitlines()]
    command = response["target"]["command"]
    assert response["frame"] == capture_frame(arrived["before"]) and arrived["command"] == command
    matching = [row for row in commands if row["sequence"] == arrived["before"]["sequence"]
                and row["command"] == command]
    assert len(matching) == 1 and response["recorded_at"] < matching[0]["at"]
    before = arrived["before"]["raw"]["game_state"]
    after = arrived["after"]["raw"]["game_state"]
    new = set(row["uuid"] for row in after["deck"]) - set(row["uuid"] for row in before["deck"])
    assert [row["id"] for row in after["deck"] if row["uuid"] in new] == ["Skewer"]
    assert after["gold"] == 116
    received = json.loads((destination / "PREDICTION.json").read_text())
    purchase = json.loads((destination / "BEFORE.jsonl").read_text())
    assert received["before"] == purchase and received["at"] > matching[0]["at"]

    # The original purchase hook supplies this state after the decision was sent.
    # Use it to check the next shelf without changing the sealed policy decision.
    replay = PolicyReplay(treasure_map_edition)
    options = dict(original_frame=response["frame"],
                   original_sources=[dict(frame=response["frame"], process=purchase)])
    obs, info = replay.env.reset(seed=int(purchase["seed"]), options=options)
    frame = replay.receive(obs, info, "reset")
    proof = json.loads((NATURAL / "NATURAL.json").read_text())
    for row in proof["physical_controls"][:-1]:
        if not row["ui_ack"]:
            frame, _ = replay.step(frame, row["public"])
    assert replay.env.info()["process_source"] == "recorded_original"
    subsequent, _ = replay.step(frame, response["action"])
    commands_after = original_actions(arrived["after"]["raw"], replay.policy_frame(subsequent), replay)
    assert replay.env.info()["process_source"] == "unknown"
    restock = replay.env.session.process_record()["purchases"][-1]
    assert (restock["replacement"], restock["new_price"]) == (
        after["screen_state"]["cards"][0]["id"], after["screen_state"]["cards"][0]["price"])

    write(destination / "SHOP_LIVE_RESULT.json", dict(action=response["action"], target=response["target"],
          source=response["process_source"], sent_at=matching[0]["at"], selected_at=response["recorded_at"],
          before_frame=response["frame"], after_sha256=arrived["after"]["raw_hash"], gold=after["gold"],
          receipt_at=received["at"], replacement=restock["replacement"], new_price=restock["new_price"],
          next_original_actions=commands_after, next_source=replay.env.info()["process_source"],
          signature=response["signature"]["state_sha256"],
          source_sha256=sha256((destination / "SHOP_RESPONSE.json").read_bytes()).hexdigest()))


def main(destination):
    stop = Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        worker = pool.submit(choose, destination, stop)
        try:
            run.launch(destination, policy_code=(run.HERE / "policy.py").read_text() + source)
        finally:
            stop.set()
        worker.result()
    verify_receipt(destination)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("destination", type=Path)
    cli.add_argument("--verify-receipt-only", action="store_true")
    args = cli.parse_args()
    (verify_receipt if args.verify_receipt_only else main)(args.destination.resolve())
