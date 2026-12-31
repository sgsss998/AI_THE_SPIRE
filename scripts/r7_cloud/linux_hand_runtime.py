"""Register the reported Dot hand-order build and compile the four missing probes."""
import argparse
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import sysconfig
import tempfile

from linux_receipt import REFERENCE, digest, elf
from linux_neow_variants import VARIANTS, kernel


TICKET = "https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7350385705"
INVENTORY = "8a93c23f28711367b06528f778db41cee722eeba65aa4cee18315f969678685f"
REGISTERED_FOUR = "d5193683877d23b3dc3bb3f3562582a6214a92ab7f9f0e2c68330cb5e22c2735"
CORE = "521b47792bfc9336fa0f9b21cead0aab249780b2d49124edee39da4e0e65b9aa"
LOG = "dcb525987307e5d8f18b6bf0d19b2a58833b088bbec3d0ed2c3f55baeec4cf1b"
HAND = "5f81347346994e460ceaa8e500ff3f08637a33f2eb4a220cff467fc8f6105fa5"
THREE = {
    "sts_env": "42f62badb910d18fd67e92ca477428d841edfcb98808b730490810b916e410ed",
    "sts_public_probe": "a6db38dd1356e73d33aaa233dd230a3d91abdbdbdf4fad6f3e277067b8584c04",
    "_fixture_setup": "406defd914f95820af74dd12d8ab3a2ecbf13d55ffe219b7e1d09d3e002450b1",
}
FOUR = {
    "_review_death_frontier": "experiments/death_frontier_review193/queue.cpp",
    "_sa_r1_privileged_top_v1": "experiments/sa_calibration_round1/privileged/probe.cpp",
    "_sa_r2_tea_pending": "experiments/sa_calibration_round2/tea_state/pending.cpp",
    "_sa_round2_event_quotes": "experiments/sa_calibration_round2/events/quote.cpp",
}
EXISTING = {"_hand_public_event_probe", "_setup_hand_commit", "_ordinary_hand_icons", "_wing_physical"}
FULL_ROUTE = {"_public_grid193": "experiments/action193_grid/grid.cpp"}


def check_host():
    if platform.system() != "Linux" or platform.machine() != "x86_64" or sys.version_info[:2] != (3, 12):
        raise ValueError("The build reported in issue 23 needs x86_64 Linux and CPython 3.12")


def checked(path, expected):
    if not path.is_file() or digest(path) != expected:
        raise ValueError(f"File absent or differs from required SHA-256 {expected}: {path}")
    return path


def source_path(runtime, relative, expected):
    path = runtime / relative
    if path.is_file() and digest(path) == expected:
        return path
    roots = [runtime / "linux_runtime"]
    parts = Path(relative).parts
    if "build" in parts:
        roots.insert(0, runtime.joinpath(*parts[:parts.index("build") + 1]))
    for root in roots:
        for other in sorted(root.rglob(path.name)):
            if other.is_file() and digest(other) == expected:
                return other
    return checked(path, expected)


def bindings(runtime):
    ref = json.loads(REFERENCE.read_bytes())["macos_build_receipts"]
    hand = next(r for r in ref if r["reference_manifest_sha256"] == HAND)
    linux = runtime / "linux_runtime"
    core = checked(linux / "libsts_core.a", CORE)
    log = checked(linux / "probes-build.log", LOG)
    sources = {}
    # Legacy manifests identify the reference build family. The static library is
    # verified against Dot's independently reported Linux hash above.
    for rel, sha in hand["original_source_hashes"].items():
        if rel.endswith(("libsts_core.a", "/BUILD.json")):
            continue
        sources[rel] = source_path(runtime, rel, sha)
    return hand, ref, core, log, sources


def import_elf(name, path, expected):
    checked(path, expected)
    meta = elf(path)
    if not meta or meta["machine_id"] != 62 or meta["bits"] != 64:
        raise ValueError(f"Expected an x86_64 ELF shared object: {path}")
    loaded = sys.modules.get(name)
    if loaded is None:
        spec = importlib.util.spec_from_file_location(name, path)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        sys.modules[name] = loaded
    if Path(loaded.__file__).resolve() != path or digest(path) != expected:
        raise ValueError(f"Another binary is loaded for {name}")
    return loaded


def existing_artifacts(runtime, path, ref, load=True):
    report = json.loads(checked(path, INVENTORY).read_bytes())
    found = {}
    for name in sorted(EXISTING):
        choices = report["artifacts"][name]
        verified = []
        for choice in choices:
            file = (runtime / choice["path"]).resolve()
            if runtime not in file.parents:
                raise ValueError(f"Registered path outside runtime for {name}")
            checked(file, choice["sha256"])
            header = elf(file)
            if not header or (header["machine_id"], header["bits"]) != (62, 64):
                raise ValueError(f"Not an x86_64 ELF for {name}: {file}")
            verified.append((choice["sha256"], str(file)))
        if len({sha for sha, path in verified}) != 1:
            raise ValueError(f"Expected one distinct Linux ELF content for {name}: {verified}")
        artifact_sha, selected = min(verified)
        entry = next(r for r in ref if (r["artifact_basename"] or "").split(".")[0] == name)
        for rel, sha in entry["original_source_hashes"].items():
            if not rel.endswith("/BUILD.json"):
                source_path(runtime, rel, sha)
        chosen = Path(selected)
        if load:
            import_elf(name, chosen, artifact_sha)
        found[name] = dict(path=str(chosen), sha256=artifact_sha, reference_pin=entry["reference_manifest_sha256"])
    return found


def pybind_headers(runtime):
    candidates = []
    configured = os.environ.get("PYBIND11_INCLUDE_DIR")
    if configured:
        candidates.append(Path(configured))
    try:
        import pybind11
        candidates.append(Path(pybind11.get_include()))
    except ImportError:
        pass
    candidates.extend((runtime / "vendor/sts_lightspeed/pybind11/include",
                       Path("/usr/local/include"), Path("/usr/include")))
    for headers in candidates:
        if (headers / "pybind11/pybind11.h").is_file():
            return headers.resolve()
    raise FileNotFoundError("pybind11 headers: set PYBIND11_INCLUDE_DIR to the path used by Dot's build")


def registration(runtime, directory, compiler, inventory, prior_hand):
    check_host()
    hand, ref, core, log, sources = bindings(runtime)
    output = Path(tempfile.mkdtemp(dir=directory, prefix="r7-hand-linux-"))
    artifacts = {}
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    for name, sha in THREE.items():
        path = runtime / "linux_runtime" / (name + suffix)
        module = import_elf(name, path, sha)
        if name == "sts_env" and (module.OBS_VERSION, module.OBS_SIZE, module.N_ACTIONS) != (4, 1761, 146):
            raise ValueError("Hand-order extension changed dimensions")
        artifacts[name] = dict(path=str(path), sha256=sha)
    env_header = next(path for rel, path in sources.items() if rel.endswith("/include/env/Env.h"))
    include_dir = output / "include"
    (include_dir / "env").mkdir(parents=True)
    shutil.copyfile(env_header, include_dir / "env/Env.h")
    includes = [include_dir, runtime / "vendor/sts_lightspeed/include",
                runtime / "vendor/json_include", Path(sysconfig.get_path("include")), pybind_headers(runtime)]
    commands = []
    build_sources = dict(FOUR)
    if prior_hand:
        previous = json.loads(checked(prior_hand, REGISTERED_FOUR).read_bytes())
        if previous["linux_core_sha256"] != CORE or previous["parent_log_sha256"] != LOG:
            raise ValueError("Previously compiled probes belong to another Linux build")
        for name in FOUR:
            item = previous["artifacts"][name]
            original = Path(item["path"])
            if not original.is_file():
                original = prior_hand.parent / original.name
            checked(original, item["sha256"])
            target = output / (name + suffix)
            shutil.copyfile(original, target)
            import_elf(name, target, item["sha256"])
            artifacts[name] = dict(item, path=str(target))
        build_sources.clear()
    if inventory:
        artifacts.update(existing_artifacts(runtime, inventory, ref))
        build_sources.update(VARIANTS)
        build_sources.update(FULL_ROUTE)
    for name, relative in build_sources.items():
        binding = next(r for r in ref if (r["artifact_basename"] or "").split(".")[0] == name)
        witness = {}
        for rel, sha in binding["original_source_hashes"].items():
            generated = "/build/" in rel and rel.endswith("GameContext.cpp")
            if not rel.endswith(("/BUILD.json", ".a", ".patch")) and not generated:
                witness[rel] = str(source_path(runtime, rel, sha))
        library = core
        variant = None
        if name in VARIANTS:
            library, variant = kernel(runtime, name, binding, output, core, compiler, includes)
        target = output / (name + suffix)
        cmd = [compiler, "-std=c++17", "-O3", "-DNDEBUG", "-fPIC", "-fvisibility=hidden",
               "-Wno-unknown-pragmas", "-shared", *["-I" + str(i) for i in includes],
               witness[relative], str(library), "-o", str(target)]
        commands.append(cmd)
        print("Building", name, flush=True)
        subprocess.run(cmd, check=True)
        sha = digest(target)
        import_elf(name, target, sha)
        artifacts[name] = dict(path=str(target), sha256=sha, reference_pin=binding["reference_manifest_sha256"])
        if variant:
            artifacts[name]["variant"] = variant
    result = dict(kind="R7 Linux hand-order build", source=TICKET, archived_hand_pin=HAND,
                  linux_core_sha256=digest(core), compiler=compiler,
                  compiler_version=subprocess.check_output([compiler, "--version"], text=True).splitlines()[0],
                  compiler_commands=commands, parent_log_sha256=digest(log), artifacts=artifacts,
                  original_linux_inventory=str(inventory) if inventory else None,
                  previous_four_registration=REGISTERED_FOUR if prior_hand else None,
                  source_checks={rel: digest(path) for rel, path in sources.items()}, full_replays=0)
    path = output / "LINUX_HAND.json"
    path.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(f"Loaded {len(artifacts)} Linux modules; built {len(commands)} probes. Registry: {path}; SHA-256: {digest(path)}")


def install(runtime, registry_path, *, profile=None, linux_probes=None):
    """Replace two build-selection functions in this process, preserving all game rules."""
    check_host()
    hand, ref, core, _, sources = bindings(runtime)
    record = json.loads(registry_path.read_bytes())
    if (record["source"] != TICKET or record["archived_hand_pin"] != HAND or
            record["linux_core_sha256"] != digest(core) or
            record["source_checks"] != {rel: digest(p) for rel, p in sources.items()}):
        raise ValueError("Linux hand registry and runtime inputs differ")
    targets = record["artifacts"]
    extra = set()
    if record.get("original_linux_inventory"):
        extra = set(EXISTING) | set(VARIANTS)
        extra.update(name for name in FULL_ROUTE if name in targets)
        for name, item in existing_artifacts(runtime, Path(record["original_linux_inventory"]), ref, load=False).items():
            if targets.get(name) != item:
                raise ValueError(f"Previously built ELF differs from the verified Linux inventory: {name}")
    if set(targets) != set(THREE) | set(FOUR) | extra:
        raise ValueError("Incomplete Linux hand registry")
    modules = {}
    for name in (*THREE, *FOUR, *sorted(extra)):
        target = targets[name]
        if name in (set(FOUR) | set(VARIANTS) | set(FULL_ROUTE)):
            path = Path(target["path"]).resolve()
            if path.parent != registry_path.parent:
                raise ValueError(f"Generated probe is outside its own recorded build directory: {path}")
            entry = next(r for r in ref if (r["artifact_basename"] or "").split(".")[0] == name)
            if target.get("reference_pin") != entry["reference_manifest_sha256"]:
                raise ValueError(f"Unexpected reference identity for {name}")
            if name in VARIANTS:
                variant = target["variant"]
                reference_source = next(sha for rel, sha in entry["original_source_hashes"].items()
                                        if rel.startswith("experiments/") and rel.endswith("/GameContext.cpp"))
                generated = path.parent / name
                checked(generated / "GameContext.cpp", reference_source)
                checked(generated / "libsts_core.a", variant["linux_archive_sha256"])
                if variant["source_sha256"] != reference_source or variant["base_archive_sha256"] != CORE:
                    raise ValueError(f"Unexpected source or base archive for {name}")
        sha = THREE.get(name, target["sha256"])
        if sha != target["sha256"]:
            raise ValueError(f"Build differs from independent Dot record: {name}")
        modules[name] = import_elf(name, Path(target["path"]).resolve(), sha)
    if (modules["sts_env"].OBS_VERSION, modules["sts_env"].OBS_SIZE, modules["sts_env"].N_ACTIONS) != (4, 1761, 146):
        raise ValueError("Wrong loaded hand-order ABI")

    candidate = importlib.import_module("experiments.policy_backend_hand_order.candidate")
    prior = candidate._load
    def select_hand(receipt_path, wanted):
        if profile is not None and Path(receipt_path).resolve() == (profile / hand["path"]).resolve():
            active = profile / hand["path"]
            if wanted not in (HAND, digest(active)):
                raise ValueError("Unknown hand-order build for Linux profile")
            actual = json.loads(active.read_bytes())
            if actual["hand_registry_sha256"] != digest(registry_path):
                raise ValueError("Linux hand-order receipt no longer matches the loaded build")
            for name in THREE:
                target = actual["modules"][name]
                if Path(target["file"]).resolve() != Path(modules[name].__file__).resolve():
                    raise ValueError("Linux hand-order receipt selected a different loaded binary")
                checked(Path(target["file"]), target["sha256"])
            return tuple(modules[n] for n in THREE)
        if wanted == HAND and Path(receipt_path).resolve() == (runtime / hand["path"]).resolve():
            checked(Path(receipt_path), HAND)
            return tuple(modules[n] for n in THREE)
        return prior(receipt_path, wanted)
    candidate._load = select_hand
    extension = importlib.import_module("experiments.policy_event_integration.session")
    prior_extension = extension.load_extension
    allowed = set(FOUR) | extra
    pins = {r["reference_manifest_sha256"]: r for r in ref if (r["artifact_basename"] or "").split(".")[0] in allowed}
    def select_probe(manifest, wanted):
        if linux_probes is not None and Path(manifest).resolve() in linux_probes:
            accepted, new_pin, name, binary, sha = linux_probes[Path(manifest).resolve()]
            if wanted not in (accepted, new_pin):
                raise ValueError(f"Unexpected Linux manifest pin for {name}")
            checked(Path(manifest), new_pin)
            return import_elf(name, binary, sha)
        if wanted not in pins:
            return prior_extension(manifest, wanted)
        entry = pins[wanted]
        if Path(manifest).resolve() != (runtime / entry["path"]).resolve():
            raise ValueError(f"Unknown manifest for {wanted}: {manifest}")
        for rel, sha in entry["original_source_hashes"].items():
            if not rel.endswith(("/BUILD.json", ".a", ".patch")) and not ("/build/" in rel and rel.endswith("GameContext.cpp")):
                source_path(runtime, rel, sha)
        return modules[entry["artifact_basename"].split(".")[0]]
    extension.load_extension = select_probe
    if "_wing_physical" in modules:
        wing = importlib.import_module("experiments.wing_removal_640.session")
        wing.observer = lambda: select_probe(wing.BUILD, wing.PIN)
    return hashlib.sha256(registry_path.read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    parser.add_argument("--existing-inventory", type=Path, help="use the original 35234ab Linux inventory for the full 14-module route")
    parser.add_argument("--registered-four", type=Path, help="reuse the independently confirmed ca23493 LINUX_HAND.json and its four ELF files")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    inventory = args.existing_inventory.resolve() if args.existing_inventory else None
    prior = args.registered_four.resolve() if args.registered_four else None
    registration(args.runtime.resolve(), args.output_dir.resolve(), shutil.which(args.cxx) or args.cxx, inventory, prior)
