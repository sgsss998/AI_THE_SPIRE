"""Verify the loaded binary against the explicit local build receipt."""
from hashlib import sha256
import json
from pathlib import Path
from .interface import InterfaceMismatch


def verify_backend_build(module):
    root = Path(__file__).resolve().parents[2]
    receipt = json.loads((root/"contracts/backend_build.json").read_text())
    expected = root/receipt["module"]["path"]
    actual = Path(module.__file__).resolve()
    if actual != expected.resolve() or sha256(actual.read_bytes()).hexdigest() != receipt["module"]["sha256"]:
        raise InterfaceMismatch("Loaded engine binary differs from the reviewed build receipt")
    if (module.OBS_VERSION, module.OBS_SIZE, module.N_ACTIONS) != (
            receipt["backend_observation_version"], receipt["backend_observation_dimension"], receipt["backend_actions"]):
        raise InterfaceMismatch("Engine layout differs from the build receipt")
    for relative, digest in receipt["source_files_sha256"].items():
        if sha256((root/relative).read_bytes()).hexdigest() != digest:
            raise InterfaceMismatch("Source changed after build freeze: " + relative)
    for auxiliary in receipt.get("auxiliary_modules", {}).values():
        if sha256((root/auxiliary["path"]).read_bytes()).hexdigest() != auxiliary["sha256"]:
            raise InterfaceMismatch("Supplementary probe module changed after build freeze")
    sources = json.loads((root/"contracts/SOURCES.json").read_text())
    overlay = sources["upstream"]["local_overlays"][0]
    if (overlay["sha256"] != receipt["overlay_sha256"] or
            sha256((root/overlay["file"]).read_bytes()).hexdigest() != receipt["overlay_sha256"]):
        raise InterfaceMismatch("Backend overlay differs from build receipt")
    return receipt
