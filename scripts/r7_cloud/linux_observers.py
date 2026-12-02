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
PAIRS = Path("experiments/sa_calibration_round7/development_pairs")
# Production observers with names that predate the _r7_ convention.
# The exact source and declaration are checked before the compiler is called.
LEGACY_OBSERVERS = {
    "_registered_louse_exits": ("registered_enemy_exits/settle.cpp", "f0bdc62ee05ee82c017ead5df4b36f9638e010fc1d927a40402cfe59719a74ce"),
    "_registered_wheel_phase": ("registered_wheel_removal/phase.cpp", "33bee3a1680b2652ed0c155c136108fa968ac6ea3ac9cd9ed02c771c9472b52b"),
    "_three_shapes_physical": ("registered_three_shapes/physical.cpp", "8fa81c7236b999e0c2b6755712f0e5cdece715bcb76e54eece906bfa0528d70b"),
    "_registered_choke_control": ("registered_louse_choke/counter.cpp", "70856186fb078719a3a062b22b2a7b4b7c0c0d5ed72b43b4d194e8c271e4e929"),
    "_registered_calendar_queue": ("registered_calendar_jaw_loot/queue.cpp", "77217c50fe0a978e7927ab55cdddce534c2f4ce3c37483b3d09d4d222dee0115"),
    "_three_shapes_settle": ("registered_three_shapes/settle.cpp", "630c08ba3881d34ad17d333f78e7c298cbf387b8d2b398feb9bdf5d42454614d"),
    "_verified_dead_poison": ("registered_sentry_boundary/cleanup.cpp", "14c7bf48068b669cd294ee8f2f1749389811e65fb0cb70faf043dcebc8d38e77"),
}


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
        legacy = LEGACY_OBSERVERS.get(name)
        if legacy is None and not re.fullmatch(r"_r7_[a-z0-9_]+", name):
            raise ValueError(f"Unknown observation module name: {name}")
        source = Path(source).resolve()
        profile = source_root or runtime
        if legacy is not None and (source != profile / PAIRS / legacy[0] or digest(source) != legacy[1]):
            raise ValueError(f"Unregistered source for {name}: {source}")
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
