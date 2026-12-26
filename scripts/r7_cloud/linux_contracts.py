"""Derive the strict parent signatures in a separate Linux runtime, preserving archived files."""
import argparse
import hashlib
import importlib
from importlib.machinery import PathFinder
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile

from linux_frontier import REF, compile_observer, witness, write
from linux_hand_runtime import THREE, bindings, checked, check_host, import_elf, install
from linux_receipt import digest

EXTRA = {
    "_ordered_fish_box": "experiments/box_omamori193/kernel.cpp",
    "_settled_death_queue": "experiments/runtime_death_boundary/queue.cpp",
    "_ordinary_death_queue": "experiments/ordinary_death193/queue.cpp",
    "_death_semantics_queue": "experiments/death_semantics193/queue.cpp",
    "_visible_spore_boundary": "experiments/natural_death_parity193/queue.cpp",
    "_sa_r5_wheel": "experiments/sa_calibration_round5/wheel/offer.cpp",
    "_r7_curse_draw": "experiments/sa_calibration_round7/grids/curse/correction.cpp",
    "_indexed_gold_reward": "experiments/stolen_gold193/module.cpp",
}
CHANGEABLE = {"state_sha256", "state_decoder_sha256", "action_source_sha256", "backend_build_sha256"}


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
    os.replace(temporary, path)


def private_tree(runtime, folder):
    # Hard-link regular files where possible; writes below always replace a directory entry.
    # Directories containing data whose names are rebound must be real private directories.
    folder.mkdir()
    def link(src, dest):
        try:
            os.link(src, dest)
        except OSError:
            shutil.copyfile(src, dest)
    for name in ("experiments", "scripts", "src", "contracts"):
        shutil.copytree(runtime / name, folder / name, copy_function=link,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in ("vendor", "build", "linux_runtime", "cpp", "patches"):
        src = runtime / name
        if src.exists():
            (folder / name).symlink_to(src, target_is_directory=src.is_dir())
    for seed in (16, 46):
        path = Path(f"native_runtime/compact_fixture_neow_transform_seed{seed}/offline_pool_evidence.json")
        if (runtime / path).is_file():
            (folder / path.parent).mkdir(parents=True)
            link(runtime / path, folder / path)


class NativePins:
    """Bind only known native manifest constants to the SHA of their real Linux receipts."""
    def __init__(self, pins):
        self.pins = pins

    def find_spec(self, fullname, path, target=None):
        if not fullname.startswith(("experiments.", "silent_env.")):
            return None
        spec = PathFinder.find_spec(fullname, path)
        if spec is None or spec.loader is None or not hasattr(spec.loader, "exec_module"):
            return None
        original = spec.loader.exec_module
        def execute(module):
            original(module)
            for key, value in tuple(vars(module).items()):
                if (isinstance(value, str) and value in self.pins and
                    re.search(r"(^PIN|_PIN$|_HASH$|_SHA$|_SHA256$)", key)):
                    setattr(module, key, self.pins[value])
        spec.loader.exec_module = execute
        return spec


DOT_FRONTIER = "c925af2a01394e7525ba42c732f421ddcb97c4689e685b91075621227ff01647"
DOT_A193 = "8a11f8a41edb4e16e2efdc98c9438ef019f3b1d1f54e6b01cc3579e3e482b423"
DOT_SETTLED = "bf8ecce14216784e3b72a3fd22b04e2451ffe598396c1caa5c1a3a917f23638c"


def copy_private(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=target.parent)
    with os.fdopen(fd, "wb") as stream, source.open("rb") as src:
        shutil.copyfileobj(src, stream)
    os.replace(temporary, target)


def stage_builds(runtime, profile, folder, registry, compiler, frontier):
    hand, refs, core, _, _ = bindings(runtime)
    original = json.loads(registry.read_bytes())["artifacts"]
    records = {name: dict(item) for name, item in original.items()}
    for name, sha in THREE.items():
        item = records[name]
        if item["sha256"] != sha:
            raise ValueError(f"Hand-order build differs from the reported Linux ELF for {name}")
        import_elf(name, Path(item["path"]).resolve(), sha)
    reused = {}
    if frontier:
        proof = json.loads(checked(frontier, DOT_FRONTIER).read_bytes())
        if proof["linux_hand_registry_sha256"] != digest(registry):
            raise ValueError("Frontier evidence belongs to a different Linux hand build")
        checked(frontier.parent / "LINUX_A193.json", DOT_A193)
        checked(frontier.parent / "LINUX_SETTLED_INTERFACE.json", DOT_SETTLED)
        name = "_settled_death_queue"
        old = checked(frontier.parent / (name + ".json"), proof["linux_death_receipt_sha256"])
        receipt = json.loads(old.read_bytes())
        path = checked(Path(receipt["file"]).resolve(), receipt["sha256"])
        if (receipt["hand_registry_sha256"] != digest(registry) or receipt["core_sha256"] != digest(core)
                or receipt["source_sha256"] != digest(runtime / EXTRA[name])):
            raise ValueError("Historical Linux queue binary has the wrong sources or ABI")
        import_elf(name, path, receipt["sha256"])
        records[name] = dict(path=str(path), sha256=receipt["sha256"])
        reused[name] = old
    for name, relative in EXTRA.items():
        if name in reused:
            continue
        ref = next(r for r in refs if (r["artifact_basename"] or "").split(".")[0] == name)
        command_dir = folder / name
        command_dir.mkdir()
        extras = []
        if name == "_indexed_gold_reward":
            upstream = "vendor/sts_lightspeed/src/sim/search/GameAction.cpp"
            raw = checked(runtime / upstream, ref["original_source_hashes"][upstream]).read_text()
            old = "actions.emplace_back(search::GameAction::RewardsActionType::GOLD);"
            if raw.count(old) != 1:
                raise ValueError("GameAction.cpp indexed gold source does not match")
            new = command_dir / "GameAction.cpp"
            new.write_text(raw.replace(old, old.replace("GOLD);", "GOLD, i);")))
            witness = next(sha for rel, sha in ref["original_source_hashes"].items()
                           if rel.startswith("experiments/") and rel.endswith("/GameAction.cpp"))
            extras = [checked(new, witness)]
        _, result = compile_observer(runtime, command_dir, name, runtime / relative,
                                     ref["original_source_hashes"][relative], registry, compiler,
                                     additional_sources=extras, variant_reference=ref if name=="_ordered_fish_box" else None)
        receipt = json.loads(result.read_bytes())
        records[name] = dict(path=receipt["file"], sha256=receipt["sha256"], compile_receipt_sha256=digest(result))
    pins, probes = {}, {}
    hand_doc = dict(platform="Linux", role="active hand-order backend", hand_registry_sha256=digest(registry),
                    core_sha256=digest(core), modules={name: dict(file=str(Path(records[name]["path"]).resolve()),
                    sha256=records[name]["sha256"]) for name in THREE})
    hand_path = profile / hand["path"]
    atomic(hand_path, hand_doc)
    pins[hand["reference_manifest_sha256"]] = digest(hand_path)
    base = next(r for r in refs if r["path"] == "contracts/backend_build.json")
    copy_private(registry, profile / base["path"])
    pins[base["reference_manifest_sha256"]] = digest(registry)
    for ref in refs:
        name = (ref["artifact_basename"] or "").split(".")[0]
        if not name or name in THREE or name not in records:
            continue
        current = records[name]
        binary = checked(Path(current["path"]).resolve(), current["sha256"])
        target = profile / ref["path"]
        atomic(target, dict(platform="Linux", name=name, file=str(binary), sha256=current["sha256"],
                            reference_family=ref["reference_manifest_sha256"], hand_registry_sha256=digest(registry),
                            compile_receipt_sha256=current.get("compile_receipt_sha256"),
                            parent_sha256=digest(profile / hand["path"])))
        if name in reused:
            copy_private(reused[name], target)
        new_pin = digest(target)
        pins[ref["reference_manifest_sha256"]] = new_pin
        probes[target.resolve()] = ref["reference_manifest_sha256"], new_pin, name, binary, current["sha256"]
    return pins, probes


STAGES = [
    ("silent_env.interface", "InterfaceSignature.for_policy_193", "contracts/policy_interface_signature_193.json", None),
    ("experiments.compact_frontier193.signatures", "signature", "experiments/compact_frontier193/SETTLED_INTERFACE.json", None),
    ("experiments.compact_decisions193.signature", "signature", "experiments/compact_decisions193/INTERFACE.json", None),
    ("experiments.compact_transitions193.signature", "signature", "experiments/compact_transitions193/INTERFACE.json", None),
    ("experiments.ordinary_reward_inventory193.signature", "signature", "experiments/ordinary_reward_inventory193/INTERFACE.json", None),
    ("silent_env.silent_a20", "interface_signature", "experiments/sa_calibration_round1/BASELINE.json", "interface"),
    ("experiments.sa_calibration_round1.release", "interface_signature", "experiments/sa_calibration_round1/R1_INTERFACE.json", None),
    ("experiments.sa_calibration_round1.privileged.session", "interface_signature", "experiments/sa_calibration_round1/privileged/INTERFACE.json", None),
    ("experiments.sa_calibration_round2.tea_state.session", "interface_signature", "experiments/sa_calibration_round2/tea_state/RESULT.json", "interface"),
    *[(f"experiments.sa_calibration_round{i}.release", "interface_signature", f"experiments/sa_calibration_round{i}/INTERFACE.json", None) for i in (3, 4, 5, 6)],
]


def source_contract(runtime, relative):
    public = REF / relative
    if public.is_file():
        return public
    match = re.match(r"experiments/sa_calibration_round([3-7])/(.*)", relative)
    if match:
        archive = REF.parent / "docs/calibration" / ("r" + match[1]) / match[2]
        if not archive.is_file():
            archive = archive.with_name(archive.name.lower())
        if archive.is_file():
            return archive
    raise FileNotFoundError(f"No published historical contract: {relative}")


def derive_all(runtime, registry, destination, compiler, frontier=None):
    check_host()
    profile = destination / "runtime"
    private_tree(runtime, profile)
    pins, probes = stage_builds(runtime, profile, destination, registry, compiler, frontier)
    sys.meta_path.insert(0, NativePins(pins))
    sys.path[:0] = [str(profile / n) for n in (".", "scripts", "src", "build", "vendor/sts-lightspeed-toolkit")]
    os.chdir(profile)
    install(runtime, registry, profile=profile, linux_probes=probes)
    completed = []
    for module, name, path, key in STAGES:
        reference_path = source_contract(runtime, path)
        archived = json.loads(reference_path.read_bytes())
        historical = archived[key] if key else archived
        function = importlib.import_module(module)
        for part in name.split("."):
            function = getattr(function, part)
        signature = function(True) if module.endswith("compact_frontier193.signatures") else function()
        data = signature.metadata()
        if set(data) != set(historical):
            raise ValueError(f"Different interface fields: {module}")
        diff = {k: (historical[k], data[k]) for k in historical if data[k] != historical[k]}
        if set(diff) - CHANGEABLE:
            raise ValueError(f"Linux logical interface differs: {module}, {diff}")
        atomic(profile / path, {**archived, key: data} if key else data)
        signature.assert_matches(json.loads((profile / path).read_bytes())[key] if key else json.loads((profile / path).read_bytes()))
        if module.endswith("compact_frontier193.signatures"):
            observed = witness(importlib.import_module(module).make_session(require_settlement=True).reset(1))
            atomic(destination / "OPENING.json", observed)
        if frontier and len(completed) < 2:
            prior_name = ("LINUX_A193.json", "LINUX_SETTLED_INTERFACE.json")[len(completed)]
            signature.assert_matches(json.loads((frontier.parent / prior_name).read_bytes()))
        completed.append(dict(module=module, reference=digest(reference_path),
                              linux=digest(profile / path), platform_specific_fields=sorted(diff)))
        atomic(destination / "LAYERS.json", completed)
        print(f"Validated Linux {module}: S{signature.observation_dimension}, A{signature.actions}", flush=True)
    return profile


def bind_v76(profile, destination):
    # This older adapter has one literal parent-identity guard at module import. Keep
    # that guard in the private Linux copy, after checking its original source, every
    # non-platform contract field, and two independent Mac state/action witnesses.
    parent = importlib.import_module("experiments.sa_calibration_round7.process_room_and_chest")
    reference = json.loads(Path(__file__).with_name("v76_openings.json").read_bytes())
    old = reference["contract"]
    signature = parent.interface_signature()
    current = signature.metadata()
    changed = {key for key in current if current[key] != old[key]}
    if set(current) != set(old) or changed - CHANGEABLE:
        raise ValueError(f"v76 source contract differs on platform-independent fields: {changed}")
    for seed, wanted in reference["openings"].items():
        frame = parent.make_session().reset(int(seed))
        signature.assert_model_dimensions(len(frame.state.vector), len(frame.supported_actions))
        actual = dict(state=hashlib.sha256(b"".join(struct.pack("<d", n) for n in frame.state.vector)).hexdigest(),
                      mask=hashlib.sha256(bytes(frame.supported_actions)).hexdigest(), page=frame.page)
        if actual != wanted:
            raise ValueError(f"v76 full opening vector or mask differs for {seed}: {actual}")
    relative = "experiments/sa_calibration_round7/ordinary_pairs/reward_inventory/map_return/integration/edition.py"
    target = profile / relative
    source = checked(target, digest(REF / relative)).read_text()
    literal = "BASE_HASH='" + old["state_sha256"] + "'"
    if source.count(literal) != 1:
        raise ValueError("Unrecognized v76 parent check")
    fd, name = tempfile.mkstemp(dir=target.parent)
    with os.fdopen(fd, "w") as stream:
        stream.write(source.replace(literal, "BASE_HASH='" + signature.state_sha256 + "'"))
    os.replace(name, target)
    write(destination, "V76_EQUIVALENCE.json", dict(historical_state_sha256=old["state_sha256"],
          linux_state_sha256=signature.state_sha256, reference_source_sha256=digest(REF / relative),
          linux_source_sha256=digest(target), checked_frame_seeds=list(reference["openings"])))



if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runtime", required=True, type=Path)
    ap.add_argument("--linux-hand", required=True, type=Path)
    ap.add_argument("--output-dir", required=True, type=Path)
    ap.add_argument("--registered-frontier", type=Path, help="Dot verified FRONTIER_EVIDENCE.json and co-located artifacts")
    ap.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = ap.parse_args()
    if not __debug__:
        ap.error("run with assertions enabled")
    output = args.output_dir.resolve()
    runtime = args.runtime.resolve()
    if output == runtime or runtime in output.parents:
        ap.error("choose a separate output directory outside the runtime")
    output.mkdir(parents=True, exist_ok=True)
    destination = Path(tempfile.mkdtemp(prefix="linux-contracts-", dir=output))
    print(f"Evidence: {destination}", flush=True)
    derive_all(runtime, args.linux_hand.resolve(), destination, shutil.which(args.cxx) or args.cxx,
               args.registered_frontier.resolve() if args.registered_frontier else None)
