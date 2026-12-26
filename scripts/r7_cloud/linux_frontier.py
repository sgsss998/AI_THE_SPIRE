"""Authenticate the Linux settled A193 signature and compare its raw opening to the Mac witness."""
import argparse
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import sysconfig
import tempfile

from linux_hand_runtime import bindings, checked, install, import_elf, pybind_headers
from linux_receipt import digest

REF = Path(__file__).resolve().parents[2] / "calibration_src"
QUEUE = "experiments/runtime_death_boundary/queue.cpp"
DEATH = "_settled_death_queue"
STATE = "89019ac486281e39461297046b0d150dc23d0571c80cacf171dcde9213a204a2"
MASK = "72913ef3a101363a08832a33e927efafb15cf03bacb6783f8c9a013bb4d523df"


def write(directory, name, record):
    path = directory / name
    with path.open("x", encoding="utf-8") as file:
        json.dump(record, file, sort_keys=True, indent=2)
        file.write("\n")
    return path


def compile_observer(runtime, destination, name, source, source_sha, registry, compiler, *, additional_sources=(), variant_reference=None, generated=False):
    _, _, core, log, sources = bindings(runtime)
    checked(source, source_sha)
    source_id = source.relative_to(destination if generated else runtime).as_posix()
    if generated:
        source_id = "generated/" + source_id
    header = next(p for key, p in sources.items() if key.endswith("/include/env/Env.h"))
    includes = [header.parents[1], runtime / "vendor/sts_lightspeed/include", runtime / "vendor/json_include",
                Path(sysconfig.get_path("include")), pybind_headers(runtime)]
    # Dot's inventory may stage the generated header in a flat content directory.
    if header.relative_to(includes[0]).as_posix() != "env/Env.h":
        include = destination / "include/env"
        include.mkdir(parents=True)
        shutil.copyfile(header, include / "Env.h")
        includes[0] = include.parent
    active_core = core
    variant = None
    if variant_reference is not None:
        from linux_neow_variants import kernel
        active_core, variant = kernel(runtime, name, variant_reference, destination, core, compiler, includes)
    out = destination / (name + sysconfig.get_config_var("EXT_SUFFIX"))
    cmd = [compiler, "-std=c++17", "-O3", "-DNDEBUG", "-fPIC", "-fvisibility=hidden", "-shared",
           *["-I" + str(directory) for directory in includes], str(source), *map(str, additional_sources), str(active_core), "-o", str(out)]
    subprocess.run(cmd, check=True)
    sha = digest(out)
    loaded = import_elf(name, out, sha)
    return loaded, write(destination, name + ".json", dict(
        kind="linux_compiled_observer", name=name, file=str(out), sha256=sha,
        source=source_id, source_sha256=source_sha,
        hand_registry_sha256=digest(registry), core_sha256=digest(core), parent_log_sha256=digest(log),
        env_header_sha256=digest(header), additional_sources={p.name: digest(p) for p in additional_sources}, variant=variant, command=cmd,
        compiler_version=subprocess.check_output([compiler, "--version"], text=True).splitlines()[0]))


def witness(frame):
    state = hashlib.sha256(b"".join(struct.pack("<d", value) for value in frame.state.vector)).hexdigest()
    mask = hashlib.sha256(bytes(frame.supported_actions)).hexdigest()
    if (state, mask, frame.page) != (STATE, MASK, "NEOW_TALK"):
        raise ValueError(f"Seed 1 Mac/Linux opening differs: state={state}, mask={mask}, page={frame.page}")
    return dict(seed=1, page=frame.page, state_fields=len(frame.state.vector), actions=len(frame.supported_actions),
                state_sha256=state, supported_mask_sha256=mask)


def derive(runtime, registry, destination, compiler):
    os.chdir(runtime)
    sys.path[:0] = [str(runtime / p) for p in (".", "scripts", "src", "build", "vendor/sts-lightspeed-toolkit")]
    identity = install(runtime, registry)
    hand, records, _, _, _ = bindings(runtime)
    ref = next(r for r in records if (r["artifact_basename"] or "").split(".")[0] == DEATH)
    _, receipt = compile_observer(runtime, destination, DEATH, runtime / QUEUE,
                                  ref["original_source_hashes"][QUEUE], registry, compiler)
    from experiments.compact_frontier193 import signatures as original
    from silent_env.interface import InterfaceSignature
    from experiments.runtime_death_boundary import session as death
    ref_a193 = json.loads((REF / "contracts/policy_interface_signature_193.json").read_bytes())
    base = InterfaceSignature.for_policy_193()
    # Every logical field of the inherited A193 interface must match the immutable source reference.
    replace(base, backend_build_sha256=ref_a193["backend_build_sha256"]).assert_matches(ref_a193)
    active = replace(base, backend_build_sha256=identity)
    write(destination, "LINUX_A193.json", active.metadata())
    snapshot = original.make_session(require_settlement=True).reset(1)
    active.assert_model_dimensions(len(snapshot.state.vector), len(snapshot.supported_actions))
    compared = witness(snapshot)
    # Preserve the original strict signer's complete input list and combine function.
    files = (*original.COMMON, "experiments/runtime_death_boundary/session.py", QUEUE)
    hashes = {key: digest(checked(runtime / key, digest(REF / key))) for key in files}
    if original.DEATH_HASH != ref["reference_manifest_sha256"] or death.PIN != original.DEATH_HASH:
        raise ValueError("Wrong archived death boundary build family")
    def signed(parent, probe):
        data = dict(hashes, death_build=probe)
        return replace(parent, state_version=snapshot.state.state_version,
                       action_adapter_version=parent.action_adapter_version + "+frontier-settled",
                       state_decoder_sha256=original.digest(dict(data, base_decoder=parent.state_decoder_sha256)),
                       action_source_sha256=original.digest(dict(data, base_actions=parent.action_source_sha256)))
    reference = json.loads((REF / "experiments/compact_frontier193/SETTLED_INTERFACE.json").read_bytes())
    signed(InterfaceSignature(**ref_a193), ref["reference_manifest_sha256"]).assert_matches(reference)
    linux = signed(active, digest(receipt))
    write(destination, "LINUX_SETTLED_INTERFACE.json", linux.metadata())
    record = dict(linux_hand_registry_sha256=identity, linux_death_receipt_sha256=digest(receipt),
                  historical_hand_reference_sha256=hand["reference_manifest_sha256"],
                  historical_death_reference_sha256=ref["reference_manifest_sha256"],
                  linux_contract_sha256=digest(destination / "LINUX_SETTLED_INTERFACE.json"),
                  historical_reference_sha256=digest(REF / "experiments/compact_frontier193/SETTLED_INTERFACE.json"),
                  opening=compared, first_reward_actions_verified=0, verified_full_replays=0)
    write(destination, "FRONTIER_EVIDENCE.json", record)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--linux-hand", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    if not __debug__:
        parser.error("run with assertions enabled")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    destination = Path(tempfile.mkdtemp(prefix="linux-a193-", dir=args.output_dir.resolve()))
    print(f"Evidence: {destination}", flush=True)
    print(json.dumps(derive(args.runtime.resolve(), args.linux_hand.resolve(), destination,
                            shutil.which(args.cxx) or args.cxx), indent=2))
