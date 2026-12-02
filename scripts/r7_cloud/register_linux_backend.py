"""Register the loaded Linux backend under its own build and A193 interface hashes."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

from linux_receipt import REFERENCE, digest, elf


def register_file(path, value):
    """Create a canonical receipt, accepting only identical contents on retry."""
    encoded = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as writer:
        writer.write(encoded)
        staging = Path(writer.name)
    try:
        try:
            os.link(staging, path)
        except FileExistsError:
            if path.read_bytes() != encoded:
                raise ValueError(f"Existing receipt differs (preserved): {path}")
    finally:
        staging.unlink()


def load_extension(runtime, name, relative_path):
    path = (runtime / relative_path).resolve()
    try:
        path_rel = path.relative_to(runtime)
    except ValueError:
        raise ValueError(f"{name} must belong to the Linux runtime tree") from None
    metadata = elf(path)
    if not metadata or not path.name.startswith(name + "."):
        raise ValueError(f"Expected {name} as an ELF shared object: {path}")
    sibling_manifest = path.parent / "BUILD.json"
    if sibling_manifest.is_file():
        siblings = json.loads(sibling_manifest.read_bytes()).get("modules", {})
        if (isinstance(siblings, dict) and "_fixture_setup" in siblings and
                siblings.get(name, {}).get("sha256") == metadata["sha256"]):
            raise ValueError(f"The hand-order manifest identifies this artifact; select the base build: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if Path(module.__file__).resolve() != path or digest(path) != metadata["sha256"]:
        raise ValueError(f"Extension identity changed during import: {name}")
    sys.modules[name] = module
    return module, {"path": str(path_rel), "sha256": metadata["sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True, help="independent Linux build tree")
    parser.add_argument("--backend", required=True, help="relative path of the base build's sts_env ELF")
    parser.add_argument("--probe", required=True, help="relative path of the same build's sts_public_probe ELF")
    parser.add_argument("--build-log", type=Path, required=True, help="preserved compiler log or compile_commands.json")
    parser.add_argument("--output-dir", type=Path, required=True, help="separate Linux contract bundle")
    args = parser.parse_args()
    if platform.system() != "Linux":
        parser.error("registration requires actually importing both ELF libraries with Linux Python")
    runtime = args.runtime.resolve()
    publication = Path(__file__).resolve().parents[2]
    output = args.output_dir.resolve()
    if output == publication or publication in output.parents or output == runtime or runtime in output.parents:
        parser.error("use a separate output directory outside both runtime and publication checkout")
    reference = json.loads(REFERENCE.read_bytes())
    sources = next(r["original_source_hashes"] for r in reference["macos_build_receipts"]
                   if r["path"] == "contracts/backend_build.json")
    mismatch = [path for path, sha in sources.items() if not (runtime / path).is_file() or digest(runtime / path) != sha]
    if mismatch:
        raise ValueError("Base source files missing or changed: " + ", ".join(sorted(mismatch)))
    inputs = json.loads((runtime / "contracts/SOURCES.json").read_bytes())
    overlay = inputs["upstream"]["local_overlays"][0]
    if (digest(runtime / overlay["file"]) != overlay["sha256"] or
            overlay["sha256"] != "43f73ec72d724dbb644c2bdd87b4f0190e93b59329ed679ea77e5a20b4337e7c" or
            inputs["upstream"]["commit"] != "482b3ef29c93746ada7d6fd0fd16885d7cc30b1f"):
        raise ValueError("Upstream revision or applied overlay differs")
    log_sha = digest(args.build_log)
    backend, primary = load_extension(runtime, "sts_env", args.backend)
    probe, auxiliary = load_extension(runtime, "sts_public_probe", args.probe)
    layout = (backend.OBS_VERSION, backend.OBS_SIZE, backend.N_ACTIONS)
    if layout != (4, 1761, 146) or not callable(getattr(probe, "inspect_env", None)):
        raise ValueError(f"Unexpected engine or probe protocol, backend layout {layout}")
    receipt = {
        "schema": "silent-backend-build-linux-v1", "platform": platform.platform(), "python": platform.python_version(),
        "upstream_commit": inputs["upstream"]["commit"], "overlay_sha256": overlay["sha256"],
        "source_files_sha256": sources, "module": primary, "auxiliary_modules": {"sts_public_probe": auxiliary},
        "backend_observation_version": layout[0], "backend_observation_dimension": layout[1], "backend_actions": layout[2],
        "build_log_sha256": log_sha, "fidelity_certified": False,
    }
    output.mkdir(parents=True, exist_ok=True)
    result = output / "backend_build.json"
    register_file(result, receipt)
    # Only the platform-dependent field is projected from the checked Mac contract;
    # the runtime must still recompute and check the whole A193 contract before use.
    policy_path = runtime / "contracts/policy_interface_signature_193.json"
    recorded = json.loads(policy_path.read_bytes())
    old_backend = recorded["backend_build_sha256"]
    old_reference = next(r["reference_manifest_sha256"] for r in reference["macos_build_receipts"]
                         if r["path"] == "contracts/backend_build.json")
    if old_backend not in {old_reference, digest(result)}:
        raise ValueError("A193 base contract belongs to another backend")
    baseline_policy = publication / "calibration_src/contracts/policy_interface_signature_193.json"
    registered = dict(json.loads(baseline_policy.read_bytes()), backend_build_sha256=digest(result))
    if dict(recorded, backend_build_sha256=registered["backend_build_sha256"]) != registered:
        raise ValueError("A193 logical contract differs from the public reference")
    register_file(output / "policy_interface_signature_193.json", registered)
    print(f"Linux ABI {layout} loaded; independently registered backend {digest(result)}. "
          f"Contracts written to {output}. No R7 replay performed.")


if __name__ == "__main__":
    main()
