"""Check the trainer's Gym binding using a sealed R7 replay without optimization."""

from argparse import ArgumentParser
from hashlib import file_digest
from importlib import import_module
import json
from pathlib import Path
from tarfile import open as open_tar
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from gymnasium.wrappers import TimeLimit
import numpy as np
import torch

from ..seven_runner.policy_replay import EDITION
from . import runtime
from .trainer import freeze_policy, load_environment, parameters


def check_checkpoint(env, model, actual_action):
    legacy = import_module(runtime.DEFAULT).interface_signature()
    current = env.signature
    assert legacy.actions == current.actions and env.action_masks()[actual_action]
    assert legacy.action_contract_sha256 != current.action_contract_sha256
    with TemporaryDirectory() as temporary:
        valid = Path(temporary) / "current.zip"
        invalid = Path(temporary) / "legacy-actions.zip"
        model.save(valid)
        assert parameters(freeze_policy(env, 0, valid)) == parameters(model)
        with ZipFile(valid) as saved, ZipFile(invalid, "w") as altered:
            data = json.loads(saved.read("data"))
            data["sa_binding"]["signature"]["action_contract_sha256"] = legacy.action_contract_sha256
            for item in saved.namelist():
                altered.writestr(item, json.dumps(data) if item == "data" else saved.read(item))
        try:
            freeze_policy(env, 0, invalid)
        except ValueError as error:
            assert str(error) == "Checkpoint state/action mapping or software changed; train a new policy"
        else:
            raise AssertionError("Legacy action contract was accepted")
    return legacy.action_contract_sha256


def run(edition, evidence):
    torch.set_num_threads(1)
    member = "final/rerun-116.json"
    with open_tar(evidence) as archive, archive.extractfile(member) as handle:
        replay = json.load(handle)
    seed = replay["seed"]
    first, second = replay["rows"][:2]
    former = replay["model_input"]["frames"][first["model_before_frame"]]
    latter = replay["model_input"]["frames"][first["model_after_frame"]]
    load_options = {"process_master": "r7-native-policy-replay-v1"}
    env = load_environment(edition, **load_options)
    try:
        initial, info = env.reset(seed=seed)
        assert env.frame.page == first["page"] and initial.size == env.signature.observation_dimension
        mask = env.action_masks()
        assert np.flatnonzero(mask).tolist() == first["retail_legal"]
        assert np.array_equal(mask, info["action_mask"])
        assert np.array_equal(initial[:32], former["state"][:32])
        model = freeze_policy(env, 0)
        weights = parameters(model)
        selected, _ = model.predict(initial, action_masks=mask, deterministic=True)
        action = int(selected)
        assert action == first["public_action"]
        bindings = env.engine._source._current.bindings
        target, = [
            dict(simulator_id=bound.simulator_id, operation=bound.operation, choice_row=bound.choice_row)
            for bound in bindings if bound.policy_id == action
        ]
        assert target == first["model_dispatches"][0]["requested_object"]
        assert target["choice_row"] == first["action_review"]["independent_visible_menu"]["original"]["actions"][0]["slot"]
        old_contract = check_checkpoint(env, model, action)

        # This is an existing action number but unavailable on the initial original screen.
        frame_id = env.frame.frame_id
        try:
            env.step(second["retail_legal"][1])
        except ValueError as error:
            assert str(error) == "Invalid or masked action"
            assert env.frame.frame_id == frame_id and not env.frame.done
        else:
            raise AssertionError("Unavailable action was accepted")

        capped = TimeLimit(env, max_episode_steps=1)
        capped.reset(seed=seed)
        next_obs, _, term, trunc, info = capped.step(action)
        assert env.frame.page == second["page"] and np.array_equal(next_obs[:32], latter["state"][:32])
        assert np.flatnonzero(info["action_mask"]).tolist() == second["retail_legal"]
        assert not term and trunc and "ending" not in info

        env.reset(seed=seed)
        for index, step in enumerate(replay["rows"], 1):
            assert env.frame.page == step["page"] and env.action_masks()[step["public_action"]]
            _, _, term, trunc, outcome = env.step(step["public_action"])
            assert not trunc and term == (index == len(replay["rows"]))
        assert outcome.get("ending") == "loss" and replay["natural_original"]["victory"] is False
        assert weights == parameters(model) and model.num_timesteps == model._n_updates == 0
        contract = env.signature.metadata()
    finally:
        env.close()
    with evidence.open("rb") as handle:
        evidence_sha256 = file_digest(handle, "sha256").hexdigest()
    return {
        "edition": edition,
        "state_sha256": contract["state_sha256"],
        "action_contract_sha256": contract["action_contract_sha256"],
        "legacy_action_contract_sha256_rejected": old_contract,
        "widths": [contract["observation_dimension"], contract["actions"]],
        "evidence_sha256": evidence_sha256,
        "evidence_member": member,
        "seed": seed,
        "original_command": first["command"],
        "original_frame_sha256": [first["original_before_hash"], first["original_after_hash"]],
        "initial_page": first["page"],
        "initial_legal": first["retail_legal"],
        "selected": action,
        "target": target,
        "next_page": second["page"],
        "following_legal": second["retail_legal"],
        "masked_action_rejected_without_step": True,
        "cap": {"terminated": False, "truncated": True, "ending": None},
        "loss": {"terminated": True, "truncated": False, "ending": "loss", "steps": index},
        "saved_policy_reloaded": True,
        "optimizer_updates": model._n_updates,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("--edition", default=EDITION)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    result = json.dumps(run(args.edition, args.evidence), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        with args.output.open("x") as output:
            output.write(result)
    print(result, end="")
