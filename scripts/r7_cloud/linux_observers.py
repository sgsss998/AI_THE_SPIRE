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
TRANSFORM = PAIRS / "registered_permanent_transforms"
TRANSFORM_INPUTS = {
    "vendor/sts_lightspeed/src/game/Game.cpp": ASTRO_INPUTS["vendor/sts_lightspeed/src/game/Game.cpp"],
    (ASTRO / "kernel.py").as_posix(): ASTRO_INPUTS[(ASTRO / "kernel.py").as_posix()],
    (TRANSFORM / "rules.py").as_posix(): "16edd5f0d5b4e1689703b255eb26d0e368f181839044cb5aa5926a4d04d692ba",
    (TRANSFORM / "transform.cpp").as_posix(): "8cc778f797f1cc224d7448bbe7564917511c8ae2e707eec8657660510a38ccec",
}
GENERATED = {
    "_r7_astro_filtered_pool": ("filtered.cpp", ASTRO / "astro_kernel.cpp", ASTRO_INPUTS, ASTRO_OUTPUT,
                                "registered_permanent_grids.kernel.source_text"),
    "_r7_permanent_event_transform": ("permanent.cpp", TRANSFORM / "transform.cpp", TRANSFORM_INPUTS,
                                      "47b1b570edbed59079737551072accae0125614248e97bf11b310cd737a847a8",
                                      "registered_permanent_transforms.rules.library"),
}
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


def checked_generated(profile, temporary_folder, source, name):
    recipe = GENERATED.get(name)
    if recipe is None or source != Path(temporary_folder).resolve() / recipe[0]:
        raise ValueError(f"No registered source generator for {name}: {source}")
    _, suffix, inputs, expected_sha, owner = recipe
    for relative, expected in inputs.items():
        checked(profile / relative, expected)
    kernel = importlib.import_module("experiments.sa_calibration_round7.development_pairs.registered_permanent_grids.kernel")
    if Path(kernel.__file__).resolve() != (profile / ASTRO / "kernel.py").resolve():
        raise ValueError("Generated observation imported from a different runtime")
    expected = (kernel.source_text() + "\n" + (profile / suffix).read_text()).encode()
    if checked(source, expected_sha).read_bytes() != expected:
        raise ValueError(f"The generated source for {name} differs from its exact recorded inputs")
    return expected_sha, inputs, owner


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
            source_sha, inputs, generator = checked_generated(profile, _temporary_folder, source, name)
            relative = Path("generated") / source.name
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
            write(build_dir, "GENERATOR.json", dict(inputs=inputs, source_sha256=source_sha, generator=generator))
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
