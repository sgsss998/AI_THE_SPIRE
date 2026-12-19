"""Verified spore resolution and generated combat-card offers with dead companions."""
from dataclasses import replace
import json
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import session as parent
from ...death_family import session as old
from silent_env.observation import schema

SPORE = old.STATUS["SPORE_CLOUD"]
VULN = old.r3.VULNERABLE
FUNGI = old.MONSTERS["FUNGI_BEAST"] + 1
FUNGI_CHECK = _local_dependencies(
    old.casualties,
    VICTIMS=old.VICTIMS | {"FUNGI_BEAST"},
    RESIDUAL=old.RESIDUAL | {"SPORE_CLOUD"},
)
POTIONS = schema()["enums"]["Potion"]
TYPES = {
    POTIONS[name] + 1: kind
    for name, kind in [
        ("ATTACK_POTION", "ATTACK"),
        ("POWER_POTION", "POWER"),
        ("SKILL_POTION", "SKILL"),
        ("COLORLESS_POTION", "COLORLESS"),
    ]
}

COLORLESS = frozenset(
    c["native_id"]
    for c in json.loads(
        (Path(__file__).resolve().parents[4] / "contracts/cards.json").read_bytes()
    )["cards"]
    if c["color"] == "COLORLESS"
)
REGEN_CHECK = _local_dependencies(old.casualties, RESIDUAL=old.RESIDUAL | {"REGEN"})
LOUSE = old.MONSTERS["GREEN_LOUSE"] + 1
STRIKE = schema()["enums"]["CardId"]["STRIKE_GREEN"] + 1


def sentry_regen(frame, w):
    if not w["rows"] or any(a["id"] != "SENTRY" for a in w["rows"]):
        return None
    if not any(a["hp"] == 0 and a["powers"].get("REGEN", 0) > 0 for a in w["rows"]):
        return None
    return REGEN_CHECK(frame, w)


def curled(before, frame, aid, w, previous):
    v = frame.state.vector
    a = before.state.vector
    for j, m in enumerate(w["rows"]):
        i = 993 + 52 * j
        if (
            v[i] != LOUSE
            or m["targetable"]
            or m["hp"]
            or not m["block"]
            or m["block"] != v[i + 3]
        ):
            continue
        key = (v[3], v[4], j, v[i + 2])
        fresh = (
            10 <= aid < 60
            and aid // 10 - 1 == j
            and a[1253 + 6 * (aid % 10)] == STRIKE
            and a[i] == LOUSE
            and a[i + 1] > 0
            and a[i + 2] == v[i + 2]
            and not a[i + 3]
            and a[i + old.STATUS["CURL_UP"]] == m["block"]
            and not m["powers"].get("CURL_UP")
            and a[902] == v[902]
        )
        if not fresh and not (a[i + 1] == 0 and previous and previous[:4] == key):
            return None
        vec = list(v)
        vec[i + 3] = 0
        check = replace(frame, state=replace(frame.state, vector=tuple(vec)))
        actors = [
            dict(actor, block=0) if k == j else actor
            for k, actor in enumerate(w["rows"])
        ]
        separated = old.casualties(check, dict(w, rows=actors))
        if separated != ([j], []):
            return None
        proof = (*key, v[902]) if fresh else previous
        return j, proof, m["block"] if v[902] == proof[4] else 0
    return None


def spore_slot(frame, w):
    checked = FUNGI_CHECK(frame, w)
    if not checked or len(checked[0]) != 1 or checked[1]:
        return None
    j = checked[0][0]
    actor = w["rows"][j]
    return (
        j
        if actor["id"] == "FUNGI_BEAST" and actor["powers"].get("SPORE_CLOUD") == 2
        else None
    )


def observed_spores(before, after, j, previous):
    a, b = before.state.vector, after.state.vector
    i = 993 + j * 52
    if (
        a[3:6] != b[3:6]
        or a[i] != b[i]
        or a[i] != FUNGI
        or a[i + 2] != b[i + 2]
        or b[i + 1] != 0
    ):
        return False
    key = (b[3], b[4], j, b[i + 2])
    if a[i + 1] == 0:
        return bool(previous and key == previous[:4])
    return (
        a[i + 1] > 0
        and a[i + SPORE] == b[i + SPORE] == 2
        and a[902] == b[902]
        and b[VULN] == a[VULN] + 2
    )


def potion_offer(previous, last_action, frame, raw, backend):
    if (
        last_action not in (70, 71)
        or previous is None
        or not previous.supported_actions[last_action]
    ):
        return False
    v = frame.state.vector
    before = previous.state.vector
    slot = last_action - 70
    held = before[17:19]
    kind = TYPES.get(held[slot])
    if (
        not kind
        or frame.engine_steps != previous.engine_steps + 1
        or before[3:10] != v[3:10]
        or v[17 + slot] != 0
        or v[18 - slot] != held[1 - slot]
    ):
        return False
    meta = raw.choice_metadata
    selected = meta["selection"]
    choices = meta["choices"]
    skip = kind != "COLORLESS"
    n = 3 + int(skip)
    if (
        selected["task_name"] != "DISCOVERY"
        or selected["input_state"] != 2
        or not selected["combat_select_active"]
        or selected["multi_task"]
        or selected["pick_count"] != 1
        or raw.hand_order.active
        or len(choices) != n
        or len(raw.hand_order.remaining) >= 10
        or any(v[i] for i in range(322 + 6 * n, 706))
    ):
        return False
    expected = [(110 + i, 81 + i, "select_offered_card") for i in range(3)] + (
        [(177, 84, "skip_offers")] if skip else []
    )
    if expected != [(b.policy_id, b.simulator_id, b.operation) for b in raw.bindings]:
        return False
    if {i for i, on in enumerate(raw.backend_mask) if on} != set(range(81, 81 + n)):
        return False
    if {i for i, on in enumerate(frame.supported_actions) if on} != {
        x[0] for x in expected
    }:
        return False
    for i, choice in enumerate(choices):
        offset = 322 + i * 6
        c = v[offset : offset + 6]
        ref = choice["source_ref"]
        if not (
            choice["slot"] == ref["public_slot"] == i
            and choice["sim_action"] == 81 + i
            and ref["base_offset"] == offset
            and choice["described"]
            and choice["legal"]
            and c[5] == 1
            and tuple(choice["parameters"]) == c[1:5]
        ):
            return False
        if i == 3:
            return (
                choice["kind_name"] == "SKIP"
                and c[0] == 6
                and ref["container"] == "displayed_skip"
            )
        ident = choice["card_identity"]
        index = int(c[1]) - 1
        if not (
            choice["kind_name"] == "CARD"
            and c[0] == 1
            and ref["container"] == "displayed_card_offers"
            and 0 <= index < len(backend.CARD_IDS)
            and ident["observation_id"] == index + 1
            and ident["native_id"] == backend.CARD_IDS[index]
            and (
                ident["native_id"] in COLORLESS
                if kind == "COLORLESS"
                else schema()["native_card_types"][str(index)] == kind
            )
        ):
            return False
    return not skip


class Residual(parent.Edges):
    def _clear_memory(self):
        super()._clear_memory()
        self._spore_proof = self._curl_proof = None

    def _publish(self, frame):
        before = self._source
        last = getattr(self, "_last_action", None)
        result = super()._publish(frame)
        v = frame.state.vector
        if (
            frame.done
            or before is None
            or frame.page != "DELEGATED"
            or before.page != "DELEGATED"
            or before.state.vector[3:6] != v[3:6]
            or not v[7]
        ):
            self._spore_proof = self._curl_proof = None
            return result
        if self.phase != old.r3.phase.UNKNOWN or frame.action_gaps:
            return result
        raw = self._backing._raw
        src = self._backing._source
        core = src._env
        if (
            raw is not src._current
            or self._source is not frame
            or raw.engine_steps != frame.engine_steps
            or frame.policy_mask != frame.supported_actions
            or raw.raw_base[993:1253] != v[993:1253]
        ):
            return result
        w = old.r3.ordinary.observer().inspect(core)
        spore = spore_slot(frame, w)
        if spore is not None and observed_spores(
            before, frame, spore, self._spore_proof
        ):
            checked = ([spore], [])
            if before.state.vector[994 + spore * 52] > 0:
                self._spore_proof = (v[3], v[4], spore, v[993 + spore * 52 + 2], v[902])
        else:
            checked = parent.casualties(frame, w) or sentry_regen(frame, w)
        curl = None
        if checked is None and isinstance(last, int):
            curl = curled(before, frame, last, w, self._curl_proof)
            if curl:
                j, self._curl_proof, _ = curl
                checked = ([j], [])
        if checked is None:
            return result
        dead, escaped = checked
        combo = (
            w["input"] == 1
            and w["queue"] == 0
            and old.checked_bindings(frame, raw, core, set(dead + escaped), False)
        )
        modal = (
            w["input"] == 2
            and w["queue"] == 0
            and potion_offer(before, last, frame, raw, src._backend)
        )
        hand = (
            w["input"] == 2
            and raw.hand_order.active
            and old.checked_bindings(frame, raw, core, set(dead + escaped), True)
        )
        if not (combo or modal or hand):
            return result
        values = list(result.state.vector)
        for j in dead:
            i = 993 + 52 * j
            # Original captures keep powers visible after an immediate follow-up action
            # while the death animation runs. Its wall time is outside the game kernel.
            proof = (
                self._spore_proof
                if spore == j
                else self._curl_proof
                if curl and curl[0] == j
                else None
            )
            normalized = not proof or proof[4] != v[902]
            if normalized and before.state.vector[i : i + 3] == v[i : i + 3]:
                values[i + 10 : i + 52] = [0] * 42
        if curl:
            j, _, amount = curl
            i = 993 + 52 * j
            values[i + 3] = 0
            values[i + old.STATUS["CURL_UP"]] = amount
        gaps = (
            ("combat_offer_inventory_actions_unverified",)
            if modal and any(v[17:19])
            else ("additional_hand_replacement_unverified",)
            if hand and raw.hand_order.selected
            else ()
        )
        partial = bool(gaps)
        self.phase = old.r3.phase.CLEAR
        self._current = replace(
            result,
            state=replace(result.state, vector=tuple(values)),
            supported_actions=frame.supported_actions,
            policy_mask=None if partial else frame.policy_mask,
            action_gaps=gaps,
        )
        return self._current


def attach(owner):
    node = owner
    while not isinstance(node, old.r3.TransitionSession):
        node = vars(node).get("delegate", vars(node).get("base"))
        if node is None:
            raise old.r3.InterfaceMismatch("No owned combat settlement")
    if type(node.pages) is not parent.Edges or node._frame is not None:
        raise old.r3.InterfaceMismatch("Expected unused split-aware combat owner")
    node.pages = Residual(delegate=node.pages._parent, backing=node.backing)
    return owner
