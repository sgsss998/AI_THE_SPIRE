"""Identify expired status labels on actors retired while combat continues."""

from ..double_split.coordinates import decode


DISPLAY_ONLY = {"Weakened", "Poison"}
OBSERVED_ACTORS = {"FuzzyLouseDefensive", "SpikeSlime_S", "SpikeSlime_M", "AcidSlime_M"}


def equivalence(difference, game, capture, frame):
    if (game["screen_type"] != "NONE" or game["room_phase"] != "COMBAT"
            or capture["stable_combat"] is not True or not frame.state.vector[7]
            or frame.policy_mask is None or frame.policy_mask != frame.supported_actions):
        return None
    actors = game["combat_state"]["monsters"]
    native = capture["monsters"]
    if not 1 < len(actors) == len(native) <= 5:
        return None
    retired = [(i, actor, observation) for i, (actor, observation) in enumerate(zip(actors, native, strict=True))
               if actor["current_hp"] <= 0 or actor["is_gone"]]
    prior, model = difference["original"], difference["model"]
    if (not 0 < len(retired) < len(actors) or len(prior) != len(retired) or len(model) != len(retired)):
        return None
    selectable_targets = {decoded.target for aid, enabled in enumerate(frame.supported_actions)
                          if enabled and (decoded := decode(aid)) is not None}
    labels = []
    for (position, actor, observation), old, cleared in zip(retired, prior, model, strict=True):
        if old == cleared:
            continue
        if (cleared != {} or not old or actor["id"] not in OBSERVED_ACTORS
                or (actor["id"], actor["current_hp"], actor["max_hp"])
                != (observation["id"], observation["hp"], observation["max_hp"])
                or actor["current_hp"] != 0 or actor["is_gone"] is not True or actor["half_dead"]
                or observation["is_dying"] is not True or observation["is_dead"]
                or any(observation[k] for k in ("half_dead", "escaped", "is_escaping"))
                or position in selectable_targets):
            return None
        status = actor["powers"]
        if (not status or any(power["id"] not in DISPLAY_ONLY or type(power["amount"]) is not int
                              or power["amount"] <= 0 for power in status)
                or {power["id"].lower(): power["amount"] for power in status} != old):
            return None
        labels.append({"slot": position, "monster": actor["id"], "original_powers": old})
    return {"retired": labels, "original": prior, "model": model} if labels else None
