"""Demonstrate R7's actual-input checks with the normal replay command."""

from argparse import ArgumentParser
from base64 import b64encode
from contextlib import nullcontext
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from struct import pack
from unittest.mock import patch
from zlib import compress

from ..seven_runner import native
from ..seven_runner.policy_replay import DRAW_TOP, EDITION, GRID_TARGETS, VISIBLE_HP
from .adjudicate import read, write_json


def wrong_read(gym_class, field):
    normal = gym_class.read

    def read_at_first_battle(self, frame):
        state = normal(self, frame)
        if frame.engine_steps == 4 and frame.state.vector[3] == 1 and frame.state.vector[7]:
            state = state.copy()
            state[field] = 0 if field == VISIBLE_HP else self.engine._source._backend.CARD_IDS.index("Neutralize") + 1
        return state

    return patch.object(gym_class, "read", read_at_first_battle)


def wrong_dispatch(gym_class):
    normal = gym_class.reset

    def reset_with_swapped_target(self, **kwargs):
        obs, info = normal(self, **kwargs)
        dispatch = self.engine.step

        def select_other_card(action, **step_kwargs):
            frame = self.frame
            if action == 111 and frame.page == "GRID" and frame.state.vector[3] == 0:
                return dispatch(110, **step_kwargs)
            return dispatch(action, **step_kwargs)

        self.engine.step = select_other_card
        return obs, info

    return patch.object(gym_class, "reset", reset_with_swapped_target)


def collect(label, archive, path, *, prefix=None, branch=None, fault=None):
    out = path / (label + ".json")
    args = [str(archive), "--development-edition", EDITION, "--output", str(out)]
    if prefix is not None:
        args.extend(("--prefix", str(prefix)))
    if branch is not None:
        args.extend(("--grid-branch", str(branch)))
    with fault or nullcontext():
        status = native.main(args)
    return status, read(out)


def view(report, decision, indices):
    row = report["rows"][decision - 1]
    packet = report["model_input"]["frames"][row["model_before_frame"]]
    return dict(decision=decision, original_frame=row["original_before_hash"],
                action=row["public_action"], frame=row["model_before_frame"],
                state=packet["state"], state_sha256=packet["observation_sha256"],
                selected_fields={i: packet["state"][i] for i in indices},
                action_mask=packet["action_mask"], action_objects=packet["action_objects"],
                action_review=row["action_review"], dispatches=row.get("model_dispatches", []),
                original_object_check=row.get("model_object_check"), source=packet["source"])


def run(development, first, second, destination):
    gym_class = import_module(EDITION).SilentA20
    battle = development / "sa1207cursorproof/recording"
    upgrade = development / "sa1207orderaudit/recording"
    jobs = [
        ("draw_correct", battle, 6, None, None, 6),
        ("first_strike", upgrade, None, first, None, 3),
        ("second_strike", upgrade, None, second, None, 3),
        ("wrong_draw", battle, 6, None, wrong_read(gym_class, DRAW_TOP), 6),
        ("wrong_strike", upgrade, None, second, wrong_dispatch(gym_class), 3),
        ("missing_hp", battle, 6, None, wrong_read(gym_class, VISIBLE_HP), 6),
        ("draw_restored", battle, 6, None, None, 6),
        ("strike_restored", upgrade, None, second, None, 3),
    ]
    reports = {}
    for label, archive, prefix, branch, fault, decision in jobs:
        code, report = collect(label, archive, destination, prefix=prefix, branch=branch, fault=fault)
        seen = view(report, decision, (VISIBLE_HP, DRAW_TOP, DRAW_TOP + 1, GRID_TARGETS, GRID_TARGETS + 1))
        case = dict(exit_code=code, first_problem=report["first_problem"], observed=seen,
                    checked_inputs=report["checked_original_inputs"], original_inputs=report["original_inputs"],
                    verified_action_decisions=report["original_action_coverage"]["verified_decisions"],
                    measured_groups=report["model_input"]["source_field_checks"])
        if branch is not None:
            case["original_evidence"] = report["original_branch"]["source_sha256"]
            case["confirmation"] = view(report, decision + 1, (VISIBLE_HP,))
        reports[label] = case
    first, second = reports["first_strike"], reports["second_strike"]
    accepted = [reports[n] for n in ("draw_correct", "first_strike", "second_strike", "draw_restored", "strike_restored")]
    if any(case["exit_code"] != 0 or case["first_problem"]
           or case["verified_action_decisions"] != case["checked_inputs"] for case in accepted):
        raise ValueError("Correct original cases did not pass")
    if [case["confirmation"]["original_object_check"]["model"] for case in (first, second)] != [[1], [2]]:
        raise ValueError("The two original upgrades were not separately observed")
    wrong = reports["wrong_draw"]
    if (wrong["exit_code"], wrong["first_problem"]["index"]) != (1, 6):
        raise ValueError("Incorrect draw was not rejected at the root decision")
    reported = wrong["first_problem"]["fields"]["model_draw_top"]
    if (reported["original"], reported["model"]) != (["Strike_G", 0], ["Neutralize", 0]):
        raise ValueError("The replay did not identify the wrong hidden face")
    baseline = reports["draw_correct"]["observed"]
    bad = wrong["observed"]
    if bad["action_mask"] != baseline["action_mask"] or bad["action_objects"] != baseline["action_objects"]:
        raise ValueError("The draw intrusion changed actions or physical objects")
    if [i for i, (x, y) in enumerate(zip(baseline["state"], bad["state"], strict=True)) if x != y] != [DRAW_TOP]:
        raise ValueError("The draw input altered more than the tested field")
    wrong = reports["wrong_strike"]
    expected, actual = wrong["first_problem"]["original"], wrong["first_problem"]["model"]
    if (wrong["exit_code"], wrong["first_problem"]["kind"], expected, actual) != (1, "wrong_action_object", 2, 1):
        raise ValueError("The replay did not catch the different physical strike")
    if wrong["observed"]["action"] != 111 or wrong["confirmation"]["original_object_check"]["model"] != [1]:
        raise ValueError("The original request or physical commit was not preserved")
    for name in ("state", "action_mask", "action_objects"):
        if wrong["observed"][name] != second["observed"][name]:
            raise ValueError("The binding test changed the input given to the policy")
    if "model_hp" not in reports["missing_hp"]["first_problem"]["fields"]:
        raise ValueError("Missing HP was not rejected")
    return dict(candidate=import_module(EDITION).interface_signature().state_sha256,
                audit_command="experiments.sa_calibration_round7.seven_runner.native",
                observations=pack_observations(reports), reports=reports, formal_accepted=0)


def pack_observations(reports):
    """Keep all input coordinates and hashes in a portable, compact evidence file."""
    observations = {}
    for case in reports.values():
        for key in ("observed", "confirmation"):
            receipt = case.get(key)
            if receipt is None:
                continue
            state = receipt.pop("state")
            binary = pack(f"<{len(state)}f", *state)
            digest = sha256(binary).hexdigest()
            if digest != receipt["state_sha256"]:
                raise ValueError("The exported float32 observation changed")
            observations.setdefault(digest, dict(
                format="f32-le+zlib+base64", count=len(state), data=b64encode(compress(binary)).decode("ascii"),
            ))
    return observations


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("development", type=Path)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir()
    result = run(args.development, args.first, args.second, args.destination)
    write_json(args.destination / "POLICY_CASES.json", result)


if __name__ == "__main__":
    main()
