"""Use the actual hand-order Linux archive for project-owned runtime-built observations."""
import importlib
from pathlib import Path
import re
import shutil
import sys

from linux_frontier import REF, compile_observer, write
from linux_hand_runtime import checked
from linux_receipt import digest


ASTRO = Path("experiments/sa_calibration_round7/development_pairs/registered_permanent_grids")
ASTRO_INPUTS = {
    "vendor/sts_lightspeed/src/game/Game.cpp": "3bc543118af326408adf408767463799f005dcff59615b94696545fa5647add4",
    (ASTRO / "kernel.py").as_posix(): "42970240bf75c09dd44293505e16d167db886e4960f1598dc7db182f024beec2",
    (ASTRO / "astro_kernel.cpp").as_posix(): "1f3af3db017eae321385ff300639bf4702113539865db4561451a9e5f2f2e43d",
}
ASTRO_OUTPUT = "ac02b7ece31eb0210b9338ea370ea596cdd05e5125d41eea790b4e7b8275fb34"
LOUSE_SOURCE = Path("experiments/sa_calibration_round7/development_pairs/registered_enemy_exits/settle.cpp")
LOUSE_SHA = "f0bdc62ee05ee82c017ead5df4b36f9638e010fc1d927a40402cfe59719a74ce"


def checked_astro(profile, temporary_folder, source, name):
    if name != "_r7_astro_filtered_pool" or source != Path(temporary_folder).resolve() / "filtered.cpp":
        raise ValueError(f"No registered source generator for {name}: {source}")
    for relative, expected in ASTRO_INPUTS.items():
        checked(profile / relative, expected)
    kernel = importlib.import_module("experiments.sa_calibration_round7.development_pairs.registered_permanent_grids.kernel")
    if Path(kernel.__file__).resolve() != (profile / ASTRO / "kernel.py").resolve():
        raise ValueError("Astrolabe generator imported from a different runtime")
    expected = (kernel.source_text() + "\n" + (profile / ASTRO / "astro_kernel.cpp").read_text()).encode()
    if checked(source, ASTRO_OUTPUT).read_bytes() != expected:
        raise ValueError("The generated Astrolabe source is not reproduced by its recorded inputs")
    return ASTRO_OUTPUT


def install_observers(runtime, registry, evidence, compiler="g++", *, source_root=None):
    destination = evidence / "on_demand_observers"
    destination.mkdir()
    loaded = {}
    builder = importlib.import_module("experiments.sa_calibration_round7.death_family.thief_rewards.observation.build")
    original = builder.build

    def build(_temporary_folder, source, name):
        louse = name == "_registered_louse_exits"
        if not louse and not re.fullmatch(r"_r7_[a-z0-9_]+", name):
            raise ValueError(f"Unknown observation module name: {name}")
        source = Path(source).resolve()
        profile = source_root or runtime
        if louse and (source != profile / LOUSE_SOURCE or digest(source) != LOUSE_SHA):
            raise ValueError(f"Unregistered louse observer source: {source}")
        generated = not source.is_relative_to(profile)
        if generated:
            source_sha = checked_astro(profile, _temporary_folder, source, name)
            relative = Path("generated/filtered.cpp")
        else:
            relative = source.relative_to(profile)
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
        if generated:
            build_source = build_dir / source.name
            shutil.copyfile(source, build_source)
            write(build_dir, "GENERATOR.json", dict(inputs=ASTRO_INPUTS, source_sha256=source_sha,
                                                   generator="registered_permanent_grids.kernel.source_text"))
        else:
            build_source = runtime / relative
        module, _ = compile_observer(runtime, build_dir, name, build_source, source_sha, registry,
                                     shutil.which(compiler) or compiler, generated=generated)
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
