"""Use the actual hand-order Linux archive for project-owned runtime-built observations."""
import importlib
from pathlib import Path
import re
import shutil
import sys

from linux_frontier import REF, compile_observer
from linux_receipt import digest


def install_observers(runtime, registry, evidence, compiler="g++", *, source_root=None):
    destination = evidence / "on_demand_observers"
    destination.mkdir()
    loaded = {}
    builder = importlib.import_module("experiments.sa_calibration_round7.death_family.thief_rewards.observation.build")
    original = builder.build

    def build(_temporary_folder, source, name):
        if not re.fullmatch(r"_r7_[a-z0-9_]+", name):
            raise ValueError(f"Unknown observation module name: {name}")
        source = Path(source).resolve()
        relative = source.relative_to(source_root or runtime)
        reference = REF / relative
        if relative.parts[:2] != ("experiments", "sa_calibration_round7") or not reference.is_file():
            raise ValueError(f"No published source for runtime observation: {relative}")
        source_sha = digest(reference)
        declaration = re.compile(r"\bPYBIND11_MODULE\s*\(\s*" + re.escape(name) + r"\s*,")
        if digest(source) != source_sha or not declaration.search(source.read_text()):
            raise ValueError(f"Observation source or module declaration differs: {relative}, {name}")
        if name in loaded:
            previous_source, module = loaded[name]
            if previous_source != source_sha:
                raise ValueError(f"Two different sources requested under {name}")
            return module
        build_dir = destination / name
        build_dir.mkdir()
        module, _ = compile_observer(runtime, build_dir, name, runtime / relative, source_sha, registry,
                                     shutil.which(compiler) or compiler)
        loaded[name] = (source_sha, module)
        return module

    # Existing call sites retain the same C++ source, Python API and frame checks.
    # Imports made after registration pick up the same function from the original module.
    for module in tuple(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("experiments.sa_calibration_round7."):
            for key, value in tuple(vars(module).items()):
                if value is original:
                    setattr(module, key, build)
    return destination
