"""Stage published inputs in a disposable runtime and probe the actual R7 edition."""

import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import traceback


REPO = Path(__file__).resolve().parents[2]
PUBLIC = REPO / "calibration_src"
REPORTS = REPO / "docs/calibration/r7"
PAIR = "experiments.sa_calibration_round7.development_pairs"
CANDIDATE = "registered_unified_candidate"
REFERENCE_HASHES = {
    "natural_act_four/original-inputs-991784430-uninterrupted.jsonl": "2084bc3aaf769c75a21a2820136cc5a089e0f73a7eeb09b8fcb4ffb59d926a50",
    "natural_act_four/ACT4_FURTHEST.json": "c64de5378e5b693a9cdf5d64dccb0dc00b52d79431634459b1b4ea958fb46d58",
    "registered_retail_convergence/HEART.json": "91c414588986c0f0c83710ff3b5626a511bae8b17ef2072dbc7bb84eb53e5c5c",
    "registered_heart_gym/GYM_REPLAY.json": "9196c8e9845a3f902d3a351d056fd38355f128169374093a3a683471ef444c5f",
    "registered_unified_candidate/GYM_REPLAY.json": "fca8e80b6a84b6f8b880ac97ea2f180519465f2afba48803e88cc1284bfd687d",
}
PORTABLE_INPUTS = {
    "experiments/reward_resolution193/RETAIL_POOLS.json": "caa7e5ac8d75a3cab0a0d43902c73fceff0f885d86c717207f2ea9ec465ed329",
    "experiments/sa_calibration_round7/combat_edges/boss_purse/ROUTES.json": "07365b4e9a911d92ea11db3636386933207e76014e4212ce3392e2d3700cdb63",
    "experiments/neow_rules_patch/neow_hp.patch": "b57575c332e121c1d922c4450b9b9baccc160b59f37c6a615781ac230a266506",
    "experiments/neow_transform_two193/transform.patch": "e9da19c3ffbe97c29b1e84f2acbf415963dfe154d8fa5b11f7955768c50c92bb"
}



def inside(path, parent):
    return path == parent or parent in path.parents


def prepare(runtime):
    copied = 0
    conflicts = []
    # Published Python/C++ sources retain paths used by signature calculations.
    # Game data and native libraries must already exist in the Linux runtime.
    source_suffixes = {".py", ".cpp", ".hpp", ".h", ".inc", ".java", ".patch", ".json"}
    sources = ((path, path.relative_to(PUBLIC)) for path in PUBLIC.rglob("*")
               if (path.suffix in source_suffixes or path.name == "CMakeLists.txt") and path.is_file())
    pool_inputs = []
    for seed in (16, 46):
        pool = REPO / f"scripts/r7_cloud/reference_pools/seed{seed}.json"
        target = Path(f"native_runtime/compact_fixture_neow_transform_seed{seed}/offline_pool_evidence.json")
        # Process-bound source inputs must agree even in a pre-existing runtime.
        pool_inputs.append((pool, target))

    def resources():
        for round_no in range(3, 8):
            archive = REPO / f"docs/calibration/r{round_no}"
            target = Path(f"experiments/sa_calibration_round{round_no}")
            if round_no in (3, 4, 5):
                # The runtime spells this filename in uppercase on case-sensitive Linux.
                yield archive / "interface.json", target / "INTERFACE.json"
            for path in archive.rglob("*"):
                if path.is_file() and path.suffix in {".json", ".jsonl", ".gz"}:
                    yield path, target / path.relative_to(archive)

    def place(src, relative, source_code):
        dest = runtime / relative
        if dest.exists():
            if source_code and dest.read_bytes() != src.read_bytes():
                conflicts.append(relative.as_posix())
            return 0
        if not inside(dest.resolve(), runtime):
            raise ValueError(f"Would write outside the temporary runtime: {dest}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with src.open("rb") as reader, dest.open("xb") as writer:
            shutil.copyfileobj(reader, writer)
        return 1

    toolkit = REPO / "scripts/r7_cloud/toolkit_verify"
    for name in ("LICENSE", "__init__.py", "lightspeed_adapter.py", "replay.py", "trace_cache.py"):
        target = Path("vendor/sts-lightspeed-toolkit")
        if name != "LICENSE":
            target /= "verify"
        copied += place(toolkit / name, target / name, source_code=True)
    copied += place(toolkit / "rewards.py", Path("vendor/sts-lightspeed-toolkit/bindings/sts_rl/rewards.py"), source_code=True)
    for src, relative in pool_inputs:
        copied += place(src, relative, source_code=True)
    for src, relative in sources:
        copied += place(src, relative, source_code=True)
    for src, relative in resources():
        copied += place(src, relative, source_code=False)
    return copied, conflicts


def check_first_reward(module, evidence):
    reference = REPORTS / "development_pairs/natural_act_four/original-inputs-991784430-uninterrupted.jsonl"
    with reference.open(encoding="utf-8") as reader:
        original = [row for row in map(json.loads, reader) if "action" in row and row["step"] <= 23]
    if [r["step"] for r in original] != list(range(24)):
        raise ValueError("Incomplete archived first-reward reference")
    projection = importlib.import_module("experiments.sa_calibration_round3.fresh.replay")
    engine = module.make_engine()
    session = module.make_session(engine)
    frame = session.reset(991784430, ascension=20, final_act=True)
    checks = []
    for row in original:
        n = row["step"]
        if n >= 19:
            state = projection.model(frame, engine)
            if row["page"] == "COMBAT_REWARD":
                menu = [kind.lower() for kind, _ in state["rewards"]]
            elif row["page"] == "CARD_REWARD":
                menu = [card.lower() for card, _ in state["offered_cards"]]
            else:
                menu = [f"x={x}" for x in state["next_x"]]
            actual = {key: state.get(key) for key in row["actual"]}
            entry = dict(step=n, menu=menu, original_menu=row["menu"], actual=actual,
                         original=row["actual"], supported=state["supported"])
            checks.append(entry)
            if actual != row["actual"] or menu != row["menu"]:
                (evidence / "FIRST_REWARD.json").write_text(json.dumps(checks, indent=2) + "\n")
                raise ValueError(f"Reward menu or state differs at boundary {n}")
        if n != 23:
            action = row["action"]
            if not frame.supported_actions[action]:
                raise ValueError(f"Original action {action} is unavailable at boundary {n}")
            frame = session.step(action, frame_id=frame.frame_id, action_version=frame.action_version)
    (evidence / "FIRST_REWARD.json").write_text(json.dumps(checks, indent=2) + "\n")


def run(runtime, evidence, replay, status, linux_hand=None, derive_linux=False, frontier=None, wheel_check=False):
    status["copied_files"], status["source_conflicts"] = prepare(runtime)
    for name, expected in PORTABLE_INPUTS.items():
        if hashlib.sha256((runtime / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Portable input differs from the source run: {name}")
    status["verified_reference_hashes"] = {}
    for name, digest in REFERENCE_HASHES.items():
        for path in (REPORTS / "development_pairs" / name,
                     runtime / "experiments/sa_calibration_round7/development_pairs" / name):
            observed = hashlib.sha256(path.read_bytes()).hexdigest()
            if observed != digest:
                raise ValueError(f"Reference conflict at {path}: observed {observed}; expected {digest}")
        status["verified_reference_hashes"][name] = digest
    base = runtime / "experiments/compact_frontier193/SETTLED_INTERFACE.json"
    base_hash = hashlib.sha256(base.read_bytes()).hexdigest()
    if base_hash != "9a650e17d43c962852cadbf05bdef75681294884e11a2732193d1108842d2844":
        raise ValueError(f"Runtime has a different historical interface file: {base}")
    if status["source_conflicts"]:
        raise ValueError("Temporary runtime contains different published sources; see source_conflicts")
    status["stage"] = "import and compute candidate signature"
    os.chdir(runtime)
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(runtime / name) for name in (".", "scripts", "src", "build", "vendor/sts-lightspeed-toolkit")]
    if linux_hand:
        compiler = shutil.which(os.environ.get("CXX", "g++")) or os.environ.get("CXX", "g++")
        status["stage"] = "authenticate Linux hand-order build and probes"
        if derive_linux:
            from linux_contracts import derive_all, bind_v76
            status["stage"] = "derive and verify Linux parent contracts in a separate runtime"
            profile = derive_all(runtime, linux_hand, evidence, compiler, frontier)
            status["linux_hand_registry_sha256"] = hashlib.sha256(linux_hand.read_bytes()).hexdigest()
            status["linux_parent_contracts"] = str(evidence / "LAYERS.json")
        else:
            from linux_hand_runtime import install
            profile = runtime
            status["linux_hand_registry_sha256"] = install(runtime, linux_hand)
        from linux_observers import install_observers
        from linux_fourth import install_fourth
        from linux_wheel_rng import install as install_wheel,verify as verify_wheel
        status["runtime_observer_receipts"] = str(install_observers(runtime, linux_hand, evidence, compiler, source_root=profile))
        wheel_reader = install_wheel(runtime,profile,linux_hand,evidence,compiler)
        status["fourth_act_receipts"] = str(install_fourth(runtime, linux_hand, evidence, compiler))
        if derive_linux:
            status["stage"] = "validate Linux v76 contract and its two complete reference openings"
            bind_v76(profile, evidence)
        status["stage"] = "import and compute Linux candidate signature"
    module = importlib.import_module(f"{PAIR}.{CANDIDATE}.edition")
    expected_path = REPORTS / "development_pairs" / CANDIDATE / "GYM_REPLAY.json"
    reference = json.loads(expected_path.read_bytes())
    signature = module.interface_signature().state_sha256
    status["actual_signature"] = signature
    status["reference_signature"] = reference["edition"]
    if signature != reference["edition"] and not linux_hand:
        raise ValueError(f"Expected signature {reference['edition']}, got {signature}")
    status["stage"] = "candidate loaded"
    if wheel_check:
        if not linux_hand:raise ValueError("The wheel RNG check requires the Linux build registration")
        verify_wheel(wheel_reader,module,evidence)
        status["matched_wheel_rng_openings"] = 2
    if not replay:
        return
    status["stage"] = "compare four first-reward actions against the original game"
    check_first_reward(module, evidence)
    status["first_reward_actions_verified"] = 4
    status["stage"] = "execute 837 original actions"
    adapter = importlib.import_module(f"{PAIR}.{CANDIDATE}.gym_env")
    checker = importlib.import_module(f"{PAIR}.registered_gym_reward_coverage.gym_check")
    checker.check(module, adapter, evidence)
    observed = json.loads((evidence / "GYM_REPLAY.json").read_bytes())
    different = sorted(k for k in set(reference) | set(observed) if observed.get(k) != reference.get(k))
    if linux_hand and observed.get("edition") == signature and "edition" in different:
        different.remove("edition")
    if different:
        raise ValueError(f"Fresh replay differs from the reference: {different}")
    status.update(stage="matched 837 actions", verified_full_replays=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True, help="existing separate working copy of the Linux runtime")
    parser.add_argument("--check-wheel-rng",action="store_true",help="compare 14 random streams and five ordered relic pools against both Mac openings")
    parser.add_argument("--replay", action="store_true", help="also play the full route after matching the signature")
    parser.add_argument("--linux-hand", type=Path, help="use this separately registered Linux hand-order build")
    parser.add_argument("--derive-linux-contracts", action="store_true",
                        help="derive separate platform signatures and compare the historical opening witnesses")
    parser.add_argument("--registered-frontier", type=Path, help="reuse the first two independently confirmed Linux parent contracts")
    args = parser.parse_args()
    if args.registered_frontier and not args.derive_linux_contracts:
        parser.error("--registered-frontier requires --derive-linux-contracts")
    if args.derive_linux_contracts and not args.linux_hand:
        parser.error("--derive-linux-contracts requires --linux-hand")
    root = args.runtime.resolve()
    tmp = Path(tempfile.gettempdir()).resolve()
    if not root.is_dir() or inside(root, REPO) or inside(REPO, root):
        parser.error("--runtime must be an existing separate work directory outside the release checkout")
    if not __debug__:
        parser.error("use Python without -O; the game checker uses assertions")
    evidence = Path(tempfile.mkdtemp(prefix="r7-probe-", dir=tmp))
    status = dict(stage="prepare public inputs", runtime=str(root), evidence=str(evidence),
                  system=platform.system(), machine=platform.machine(), python=sys.version,
                  verified_full_replays=0)
    try:
        status["release_commit"] = subprocess.check_output(
            ["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
        run(root, evidence, args.replay, status, args.linux_hand.resolve() if args.linux_hand else None, args.derive_linux_contracts,
            args.registered_frontier.resolve() if args.registered_frontier else None,args.check_wheel_rng)
    except Exception as exc:
        status.update(error=repr(exc), missing_file=getattr(exc, "filename", None),
                      missing_module=getattr(exc, "name", None), traceback=traceback.format_exc())
        print(status["traceback"], file=sys.stderr)
    finally:
        (evidence / "STATUS.json").write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
        print(f"{status['stage']}; verified full replays: {status['verified_full_replays']}; evidence: {evidence}")
    return int("error" in status)


if __name__ == "__main__":
    sys.exit(main())
