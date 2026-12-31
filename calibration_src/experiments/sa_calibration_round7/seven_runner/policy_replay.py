"""Observe the actual policy call and retain original-side checks for R7 replay."""

from dataclasses import replace
from hashlib import sha256

import numpy as np

from experiments.action193_grid.session import witness
from experiments.wing_removal_640.session import current_deck
from silent_env.action193 import choice_action

from ..double_split.coordinates import decode
from ..background_native import shop_evidence
from ..ordinary_pairs.reward_inventory.map_return.ordinary_reward import MAP_MEMORY_START


EDITION = "experiments.sa_calibration_round7.shop_door.treasure_map_edition"
DECK_GRID = 2683
GRID_TARGETS = 2684
VISIBLE_HP = 0
IN_COMBAT = 7
DRAW_TOP = 3118
CHOICES = 322
CHOICE_WIDTH = 6
CHOICE_COUNT = 64
PERMANENT_GRID = 4
MAP = 5
RETURN = 176
REWARD_KIND = {3: "POTION", 4: "GOLD", 15: "CARD"}
WHEEL_ACTIONS = {
    "WHEEL_DECAY_PLAY": "wheel_play",
    "WHEEL_DECAY_SPIN": "wheel_spin",
    "WHEEL_DECAY_PRIZE": "wheel_claim_prize",
    "WHEEL_DECAY_LEAVE": "wheel_leave",
}


def original_deck_positions(game, capture):
    """Map original card objects to positions without using the model."""
    grid = game["screen_state"]
    evidence = capture["public_ui"]["fields"].get("selection")
    if evidence is None:
        return None
    deck = {item["uuid"]: i for i, item in enumerate(game["deck"])}
    native_keys = ("uuid", "id", "times_upgraded")
    bridge_keys = ("uuid", "id", "upgrades")
    native = [tuple(item[k] for k in native_keys) for item in evidence["target_group"]]
    bridge = [tuple(item[k] for k in bridge_keys) for item in grid["cards"]]
    if native != bridge or len(deck) != len(game["deck"]) or any(uuid not in deck for uuid, _, _ in native):
        return None
    return [deck[uuid] for uuid, _, _ in native]


def original_upgrades(before, after):
    a = before["deck"]
    b = after["deck"]
    if [(c["uuid"], c["id"]) for c in a] != [(c["uuid"], c["id"]) for c in b]:
        return None
    return [i for i, (old, new) in enumerate(zip(a, b, strict=True))
            if old["upgrades"] != new["upgrades"]]


class PolicyReplay:
    def __init__(self, interface, *, recorded_original=False):
        self.env = interface.SilentA20(process_master="r7-native-policy-replay-v1")
        self.recorded_original = recorded_original
        self.snapshot = None
        self.observations = {}

    def reset(self, seed):
        options = {"original_sources": ()} if self.recorded_original else None
        obs, info = self.env.reset(seed=seed, options=options)
        return self.receive(obs, info, "reset")

    def receive(self, obs, info, entry):
        """Capture values at the same public call used to supply the policy."""
        mask = self.env.action_masks()
        frame = self.env.frame
        if (obs.shape != self.env.observation_space.shape or mask.shape != (self.env.action_space.n,)
                or not np.isfinite(obs).all() or not np.array_equal(info["action_mask"], mask)):
            raise ValueError("Invalid model input or conflicting policy masks")
        actual = tuple(bool(x) for x in mask)
        state = obs.tolist()
        snapshot = replace(frame, state=replace(frame.state, vector=tuple(state)),
                           supported_actions=actual, policy_mask=actual)
        binding = self.bindings(snapshot)
        self.observations[frame.frame_id] = dict(
            source=entry, page=frame.page, engine_steps=frame.engine_steps, action_version=frame.action_version,
            observation_dtype=obs.dtype.name, observation_sha256=sha256(obs.tobytes()).hexdigest(),
            state=state, action_mask=list(actual), action_objects=binding,
            process_source=info.get("process_source"),
            original_settlement_actions=info.get("original_settlement_actions", {}),
        )
        self.snapshot = snapshot
        return frame

    def policy_frame(self, frame):
        if self.snapshot is None or self.snapshot.frame_id != frame.frame_id:
            raise ValueError("Policy observation belongs to a different replay frame")
        return self.snapshot

    def bindings(self, frame):
        raw = self.env.engine._source._current
        vector = frame.state.vector
        if raw.engine_steps != frame.engine_steps:
            raise ValueError("Action objects belong to a different engine step")
        backend = {b.policy_id: dict(simulator_id=b.simulator_id, operation=b.operation,
                                     choice_row=b.choice_row) for b in raw.bindings}
        shelf = shop_evidence.model_shelf(frame, self.env.engine) if frame.page == "SHOP_SCREEN" else None
        store_bindings = {b.choice_row: b for b in raw.bindings if b.operation == "shop_internal_slot"} if shelf else {}
        choice_slots = {choice_action(i): i for i in range(CHOICE_COUNT)}
        grid = None
        selected = None
        pending = getattr(self.env.engine, "_ordinary_map_reward", None)
        if vector[6] == PERMANENT_GRID and vector[DECK_GRID] == 2:
            live = witness().describe(self.env.engine._source._env)
            if live["active"] and live["steps"] == frame.engine_steps:
                grid = live["rows"]
                selected = [i for i, _ in enumerate(grid) if vector[CHOICES + CHOICE_WIDTH * i + 3]]
        result = {}
        for action, allowed in enumerate(frame.policy_mask):
            if not allowed:
                continue
            item = dict(backend.get(action, {}))
            slot = choice_slots.get(action)
            physical = decode(action)
            if shelf and 0 <= action - 110 < len(shelf):
                shop_slot, _ = shelf[action - 110]
                target = store_bindings.get(shop_slot)
                adapter = self.env.engine._inner._commands.get(action)
                if adapter in (("r7_potion_refused", shop_slot), ("full_potions", shop_slot)):
                    item = dict(operation="r7_potion_refused", choice_row=shop_slot)
                elif target is not None and target.simulator_id == 81 + shop_slot:
                    item = dict(simulator_id=target.simulator_id, operation=target.operation, choice_row=shop_slot)
                else:
                    raise ValueError(f"Policy action {action}, shop slot {shop_slot} has no physical binding: {adapter!r}")
            elif action == 110 and frame.page in WHEEL_ACTIONS:
                item = dict(operation=WHEEL_ACTIONS[frame.page], choice_row=0)
            elif action == RETURN and vector[6] == MAP and pending is not None:
                floor, x, y, gold, card, potion = pending.inventory[:6]
                rewards = ["CARD"] * card + ["GOLD"] * gold + ["POTION"] * potion
                item = dict(operation="return_to_ordinary_reward", floor=floor,
                            map_x=x, map_y=y, rewards=rewards)
            elif grid is not None and slot is not None and slot < len(grid):
                _, _, deck_index = grid[slot]
                item.update(grid_slot=slot, deck_index=deck_index)
            elif grid is not None and action == 172 and len(selected) == 1:
                item.update(grid_slot=selected[0], deck_index=grid[selected[0]][2])
            elif vector[6] == MAP and item.get("operation") == "choose_map_node":
                # Policy slots are dense, while the backend uses the map column as its slot.
                row = item["choice_row"]
                kind, x, room, _, _, enabled = vector[CHOICES + CHOICE_WIDTH * row:
                                                        CHOICES + CHOICE_WIDTH * (row + 1)]
                if kind == 7 and enabled:
                    item.update(map_slot=slot, map_x=int(x), map_y=int(vector[11]) + 1,
                                map_room=int(room))
            elif physical is not None:
                item.update(item_slot=physical.item, enemy_slot=physical.target, target_type=physical.kind)
            elif 0 <= action < 10:
                item.update(item_slot=action, target_type="play")
            elif 70 <= action < 75 or 105 <= action < 110:
                item.update(item_slot=action % 5, target_type="potion")
            result[action] = item
        return result

    def compare_reward_return(self, frame, expected):
        packet = self.observations[frame.frame_id]
        received = packet["action_objects"].get(RETURN)
        shown = sorted(REWARD_KIND.get(int(kind), f"UNKNOWN:{kind}") for kind
                       in packet["state"][MAP_MEMORY_START:CHOICES + CHOICE_WIDTH * CHOICE_COUNT:CHOICE_WIDTH]
                       if kind not in (0, 1))  # The kind-1 rows name cards in the kind-15 reward.
        return dict(original=expected, model=received, model_rewards=shown,
                    same_object=received == expected, same_state=shown == expected["rewards"])

    def step(self, frame, action):
        packet = self.observations[self.policy_frame(frame).frame_id]
        receipt = dict(requested_action=action, before_frame=frame.frame_id,
                       requested_object=packet["action_objects"].get(action))
        grid_action = frame.state.vector[6] == PERMANENT_GRID and frame.state.vector[DECK_GRID] == 2
        original_deck = current_deck(self.env.engine) if grid_action and action == 172 else None
        obs, _, terminated, truncated, info = self.env.step(action)
        if truncated or terminated != self.env.frame.done:
            raise ValueError("Unexpected policy replay terminal flags")
        next_frame = self.receive(obs, info, "step")
        receipt["after_frame"] = next_frame.frame_id
        if grid_action and 110 <= action < 170:
            choices = self.observations[next_frame.frame_id]["action_objects"]
            receipt["actual_deck_index"] = choices.get(172, {}).get("deck_index")
        if original_deck is not None:
            after_deck = current_deck(self.env.engine)
            if len(after_deck) == len(original_deck):
                receipt["changed_deck_indices"] = [
                    i for i, (before, after) in enumerate(zip(original_deck, after_deck, strict=True))
                    if before != after
                ]
        return next_frame, receipt

    def compare(self, frame, snap, capture):
        actual = self.policy_frame(frame)
        game = snap["raw"]["game_state"]
        vector = actual.state.vector
        differences = {}
        fields = ["model_hp"]
        if int(vector[VISIBLE_HP]) != game["current_hp"]:
            differences["model_hp"] = dict(original=game["current_hp"], model=vector[VISIBLE_HP])
        physical = capture["public_ui"].get("visible_controls_v1", {}).get("draw_pile_bottom_to_top")
        original_combat = (capture["stable_decision"] and game["room_phase"] == "COMBAT"
                           and game["screen_type"] in ("NONE", "HAND_SELECT")
                           and bool(game.get("combat_state")))
        if original_combat:
            fields.append("model_in_combat")
            if vector[IN_COMBAT] != 1:
                differences["model_in_combat"] = dict(original=1, model=vector[IN_COMBAT],
                                                       observation_index=IN_COMBAT)
        if original_combat and physical:
            fields.append("model_draw_top")
            card = physical[-1]
            source = self.env.engine._source
            names = source._backend.CARD_IDS
            ident, level = map(int, vector[DRAW_TOP:DRAW_TOP + 2])
            got = [names[ident - 1], level] if 0 < ident <= len(names) else None
            expected = [card["id"], card["upgrades"]]
            if got != expected:
                differences["model_draw_top"] = dict(original=expected, model=got, observation_index=DRAW_TOP)
        if (game["screen_type"] == "GRID" and game["screen_state"]["for_upgrade"]
                and not game["screen_state"]["confirm_up"] and vector[DECK_GRID] == 2):
            positions = original_deck_positions(game, capture)
            if positions is not None:
                fields.append("model_grid_targets")
                objects = self.observations[frame.frame_id]["action_objects"]
                actual_choices = {aid: details for aid, details in objects.items()
                                  if details.get("grid_slot") is not None}
                expected = {choice_action(i): target for i, target in enumerate(positions)}
                for aid in sorted(set(actual_choices) | set(expected)):
                    obj = actual_choices.get(aid)
                    target = obj["deck_index"] if obj else None
                    shown = int(vector[GRID_TARGETS + obj["grid_slot"]]) - 203 if obj else None
                    if (target, shown) != (expected.get(aid), expected.get(aid)):
                        differences.setdefault("model_grid_targets", []).append(
                            dict(action=aid, original=expected.get(aid), physical=target, model=shown))
        return fields, differences


def grid_dispatch(row, model_row, capture):
    before, after = (row[side]["raw"]["game_state"] for side in ("before", "after"))
    reports = model_row.get("model_dispatches", [])
    if before["screen_type"] != "GRID" or not reports or not before["screen_state"]["for_upgrade"]:
        return {}
    command = row["command"].split()
    if command[0] == "choose" and len(command) == 2:
        slots = original_deck_positions(before, capture)
        if slots is None:
            return {}
        expected = slots[int(command[1])]
        received = reports[0].get("actual_deck_index")
        field = "upgrade_selection_object"
    elif command == ["confirm"]:
        expected = original_upgrades(before, after)
        if expected is None:
            return {}
        received = reports[0].get("changed_deck_indices")
        field = "upgrade_confirmed_object"
    else:
        return {}
    return dict(field=field, original=expected, model=received, matches=expected == received)
