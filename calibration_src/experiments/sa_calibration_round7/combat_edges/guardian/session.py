"""Bind the whole living combat menu and preserve immediate death cues at original decisions."""
from dataclasses import replace
from experiments.sa_calibration_round7.death_family import session as ordinary
from silent_env.observation import schema

enum = schema()["enums"]
LICE = {"RED_LOUSE", "GREEN_LOUSE"}
EARLY = {"RED_LOUSE", "ACID_SLIME_S"}
GUARDIAN = enum["MonsterId"]["THE_GUARDIAN"] + 1
ATTACK = enum["Intent"]["ATTACK"] + 1
ATTACK_BUFF = enum["Intent"]["ATTACK_BUFF"] + 1
SELF_CARDS = {enum["CardId"][name] + 1 for name in ("OUTMANEUVER", "SURVIVOR")}
FORGE = enum["Potion"]["BLESSING_OF_THE_FORGE"] + 1


def settle(frame, result, before, raw, core):
    v = frame.state.vector
    old = before.state.vector
    if (
        frame.done
        or before.done
        or frame.page != "DELEGATED"
        or before.page != "DELEGATED"
        or v[3:6] != old[3:6]
        or v[6:8] != (9, 1)
        or not any(v[i + 4] and v[i + 1] == 0 for i in range(993, 1253, 52))
        or raw.engine_steps != frame.engine_steps
        or raw.raw_base[993:1253] != v[993:1253]
        or frame.action_gaps
        or frame.policy_mask != frame.supported_actions
    ):
        return result
    w = ordinary.r3.ordinary.observer().inspect(core)
    checked = ordinary.casualties(frame, w)
    if not checked or checked[1] or w["input"] != 1 or w["queue"]:
        return result
    dead, _ = checked
    data = list(result.state.vector)
    for j in dead:
        i = 993 + 52 * j
        actor = w["rows"][j]
        if (
            actor["id"] in EARLY
            and old[i] == v[i]
            and old[i + 2] == v[i + 2]
            and old[i + 1] > 0
            and v[i + 1] == 0
            and old[902] == v[902]
            and actor["powers"]
            and set(actor["powers"]) <= {"STRENGTH", "WEAK"}
        ):
            for name in actor["powers"]:
                o = ordinary.STATUS[name]
                if old[i + o] == v[i + o] == actor["powers"][name]:
                    data[i + o] = v[i + o]
    if tuple(data) != result.state.vector:
        result = replace(result, state=replace(result.state, vector=tuple(data)))
    if (
        len(w["rows"]) == 3
        and len(dead) == 2
        and all(a["id"] in LICE for a in w["rows"])
        and ordinary.checked_bindings(frame, raw, core, set(dead), False)
    ):
        bits = list(result.supported_actions)
        for j in range(10):
            if v[1253 + 6 * j] in SELF_CARDS and v[1256 + 6 * j : 1258 + 6 * j] == (
                1,
                0,
            ):
                bits[j] = frame.supported_actions[j]
        if v[16:22] == (2, FORGE, 0, 0, 0, 0):
            bits[70] = frame.supported_actions[70]
            bits[105] = frame.supported_actions[105]
        bits = tuple(bits)
        if bits == frame.supported_actions:
            return replace(
                result, supported_actions=bits, policy_mask=bits, action_gaps=()
            )
        if bits != result.supported_actions:
            return replace(result, supported_actions=bits, policy_mask=None)
    return result


def attach(owner):
    node = owner
    while not isinstance(node, ordinary.r3.TransitionSession):
        node = vars(node).get("delegate", vars(node).get("base"))
        if node is None:
            raise ordinary.r3.InterfaceMismatch("Missing combat decision owner")
    pages = node.pages
    if node._frame is not None or getattr(pages, "_guardian_controls", False):
        raise ordinary.r3.InterfaceMismatch("Install once before reset")
    previous = pages._publish

    def publish(frame):
        before = pages._source
        result = previous(frame)
        if before is None or pages._source is not frame:
            return result
        raw = pages._backing._raw
        source = pages._backing._source
        if raw is None or raw is not source._current:
            return result
        result = settle(frame, result, before, raw, source._env)
        pages._current = result
        return result

    pages._publish = publish
    pages._guardian_controls = True
    return owner


def guardian_terminal(before, aid, f, engine):
    if (
        before is None
        or aid != 170
        or not f.done
        or f.state.vector[993] != GUARDIAN
        or len(f.state.vector) < 1253
    ):
        return f
    v = f.state.vector
    a = before.state.vector
    i = 993
    raw = engine._source._current
    if (
        raw is None
        or raw.engine_steps != f.engine_steps
        or not engine._source._env.lost
    ):
        return f
    lower = raw.raw_base
    if (
        a[i] != GUARDIAN
        or any(v[k] for k in range(i + 52, 1253, 52))
        or v[3:8] != a[3:8]
        or v[0] != 0
        or a[0] <= 0
        or f.engine_steps != before.engine_steps + 1
        or a[902] != v[902]
        or v[i + 1] <= 0
        or any(f.supported_actions)
        or a[i + 7] != ATTACK
        or a[i + 9] != 1
        or a[i + 8] < a[0] + a[900]
        or v[i + 7 : i + 10] != a[i + 7 : i + 10]
        or lower[i] != GUARDIAN
        or lower[i + 7] != ATTACK_BUFF
        or lower[i + 9] != 2
    ):
        return f
    # The dead player's screen retains the announced attack and damage. The archived
    # serializer obtains the hit count from the move subsequently selected by the Guardian.
    return replace(
        f, state=replace(f.state, vector=v[: i + 9] + (lower[i + 9],) + v[i + 10 :])
    )


class Final:
    def __init__(self, owner, engine):
        self.delegate = owner
        self.engine = engine
        self._latest = None

    def __getattr__(self, name):
        return getattr(self.delegate, name)

    def reset(self, *args, **kw):
        with self.delegate._lock:
            self._latest = self.delegate.reset(*args, **kw)
            return self._latest

    def reset_fixture(self, *args, **kw):
        with self.delegate._lock:
            self._latest = self.delegate.reset_fixture(*args, **kw)
            return self._latest

    def step(self, aid, **kw):
        with self.delegate._lock:
            previous = self._latest
            self._latest = guardian_terminal(
                previous, aid, self.delegate.step(aid, **kw), self.engine
            )
            return self._latest
