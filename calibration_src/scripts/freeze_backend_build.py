#!/usr/bin/env python3
"""Record the built engine and exact local overlay; never waive source mismatches."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def freeze():
    vendor = ROOT / "vendor/sts_lightspeed"
    sources = json.loads((ROOT / "contracts/SOURCES.json").read_text())
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=vendor, text=True).strip()
    if commit != sources["upstream"]["commit"]:
        raise RuntimeError("Wrong base source commit")
    overlays = sources["upstream"].get("local_overlays", [])
    if len(overlays) != 1:
        raise RuntimeError("Expected the declared map overlay")
    patch = ROOT / overlays[0]["file"]
    if digest(patch) != overlays[0]["sha256"]:
        raise RuntimeError("Overlay bytes changed")
    diff = subprocess.check_output(["git", "diff", "--", "include/env/Env.h", "src/env/Env.cpp"], cwd=vendor)
    changed = subprocess.check_output(["git", "diff", "--name-only"], cwd=vendor, text=True).splitlines()
    if diff != patch.read_bytes() or set(changed) != {"include/env/Env.h", "src/env/Env.cpp"}:
        raise RuntimeError("Working source differs from the recorded overlay")
    modules = list((ROOT / "build").glob("sts_env*.so"))
    if len(modules) != 1:
        raise RuntimeError("Expected one unambiguous compiled backend module")
    files = {}
    for folder in (vendor/"include", vendor/"src", vendor/"bindings", ROOT/"vendor/json_include", ROOT/"cpp"):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix in {".h", ".hpp", ".cpp"}:
                files[str(path.relative_to(ROOT))] = digest(path)
    files["CMakeLists.txt"] = digest(ROOT/"CMakeLists.txt")
    out = {
        "schema": "silent-backend-build-v1", "created_utc": datetime.now(timezone.utc).isoformat(),
        "upstream_commit": commit, "overlay_sha256": digest(patch),
        "backend_observation_version": 4, "backend_observation_dimension": 1761, "backend_actions": 146,
        "module": {"path": str(modules[0].relative_to(ROOT)), "sha256": digest(modules[0])},
        "source_files_sha256": files, "platform": platform.platform(),
        "auxiliary_modules": {"sts_public_probe": {"path": str(p.relative_to(ROOT)), "sha256": digest(p)}
                              for p in (ROOT/"build").glob("sts_public_probe*.so")},
        "python": platform.python_version(), "openmp": False,
        "fidelity_certified": False,
    }
    (ROOT/"contracts/backend_build.json").write_text(json.dumps(out, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k!="source_files_sha256"},ensure_ascii=False))


if __name__ == "__main__":
    freeze()
