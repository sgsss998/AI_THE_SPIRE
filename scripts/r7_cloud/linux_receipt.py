"""Inventory actual Linux shared objects and inputs, independently of macOS pins."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
import sysconfig
import tempfile


REFERENCE = Path(__file__).with_name("linux_reference.json")


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def elf(path):
    with path.open("rb") as stream:
        header = stream.read(64)
    if len(header) < 52 or header[:4] != b"\x7fELF" or header[4] not in (1, 2) or header[5] not in (1, 2):
        return None
    endian = "<" if header[5] == 1 else ">"
    elf_type, machine = struct.unpack_from(endian + "HH", header, 16)
    if elf_type != 3:
        return None
    return {"machine_id": machine, "bits": header[4] * 32, "sha256": digest(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True, help="Linux source and build tree")
    parser.add_argument("--build-log", action="append", type=Path, default=[], help="original build log or compile_commands.json; repeatable")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    runtime = args.runtime.resolve()
    if not runtime.is_dir():
        parser.error("--runtime must be an existing directory")
    reference = json.loads(REFERENCE.read_bytes())
    observed_names = set(reference["observed_extension_names"])
    expected_names = observed_names | {
        r["artifact_basename"].split(".")[0] for r in reference["macos_build_receipts"] if r["artifact_basename"]
    }
    artifacts = defaultdict(list)
    other_formats = []
    for path in sorted(runtime.rglob("*.so")):
        name = path.name.split(".")[0]
        if name in expected_names:
            rel = str(path.relative_to(runtime))
            details = elf(path)
            if details is None:
                other_formats.append(rel)
            else:
                artifacts[name].append(dict(path=rel, **details))
    reference_sources = defaultdict(set)
    for receipt in reference["macos_build_receipts"]:
        for rel, sha in receipt["original_source_hashes"].items():
            reference_sources[rel].add(sha)
    inputs = {}
    for rel, hashes in sorted(reference_sources.items()):
        file = runtime / rel
        actual = digest(file) if file.is_file() else None
        inputs[rel] = dict(actual=actual, reference=sorted(hashes), matches=actual in hashes)
    data = {
        "kind": "independent Linux artifact inventory; no import, replay, or authorization of binaries",
        "reference_sha256": digest(REFERENCE), "platform": platform.platform(), "python": sys.version,
        "python_soabi": sysconfig.get_config_var("SOABI"),
        "release_git": subprocess.check_output(["git", "-C", str(REFERENCE.parent), "rev-parse", "HEAD"], text=True).strip(),
        "artifacts": dict(artifacts), "non_elf_or_not_shared": other_formats,
        "observed_extension_names_without_elf": sorted(observed_names - artifacts.keys()),
        "all_reference_names_without_elf": sorted(expected_names - artifacts.keys()),
        "paths_with_multiple_artifacts": {k: v for k, v in artifacts.items() if len(v) > 1},
        "reference_input_hashes": inputs,
        "build_logs": [{"name": p.name, "sha256": digest(p)} for p in args.build_log],
        "verified_full_replays": 0,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output_dir, delete=False) as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
        staging = Path(handle.name)
    target = args.output_dir / "LINUX_BUILD_INVENTORY.json"
    staging.replace(target)
    print(f"Identified {len(artifacts)} distinct extension names in ELF shared objects; "
          f"{len(data['observed_extension_names_without_elf'])} of the 14 observed names absent. Inventory: {target}")


if __name__ == "__main__":
    main()
