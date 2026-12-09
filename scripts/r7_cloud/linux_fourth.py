"""Build the candidate's fourth-act battle implementation from identical rendered C++ sources on Linux."""
from functools import lru_cache
import hashlib
import importlib
from pathlib import Path
import shutil
import subprocess
import sysconfig

from linux_frontier import write
from linux_hand_runtime import bindings, import_elf, pybind_headers
from linux_receipt import digest

WRAPPERS = {True: "f81bdec2cd72c2f1028415928edae42b7e6c47e6f7246c63a7f0a5461ae74760",
            False: "1f0cd91f874445ecd5879e32f399fd427411d9a46e39a8ec5ceb9e98816cbf6f"}
RULES = {"BattleContext.cpp": "7b4f5bf72d4aa19c9e8f303b2343986660f81023e7ad3f0f5aa3f39ffa781258",
         "MonsterSpecific.cpp": "d530141d9b486da1507797645c19ce345d3485fc079c8e6ba4ebbe0463b382b3",
         "Monster.cpp": "8279b6533c7b8babfc466d18e675ff4d89972913200dbe58b52669b33ce1c21b",
         "BattleScumSearcher2.cpp": "50f56ee463942c5a16e09cd51def3f2590c43e957486262eb515efd4cf7a61fb"}
SOURCE_DIR = "experiments.sa_calibration_round7.development_pairs.act_four_edits.training_check.build"


def content(text):
    return hashlib.sha256(text.encode()).hexdigest()


def install_fourth(runtime, registry, evidence, compiler):
    reference = importlib.import_module(SOURCE_DIR)
    _, _, core, _, sources = bindings(runtime)
    raw = next(p for rel, p in sources.items() if rel.endswith("/sources/sts_env.cpp"))
    env = next(p for rel, p in sources.items() if rel.endswith("/include/env/Env.h"))
    root = evidence / "fourth_act"
    root.mkdir()
    includes = root / "include/env"
    includes.mkdir(parents=True)
    shutil.copyfile(env, includes / "Env.h")
    flags = [compiler, "-std=c++17", "-O3", "-DNDEBUG", "-fPIC", "-fvisibility=hidden",
             "-I" + str(includes.parent), "-I" + str(runtime / "vendor/sts_lightspeed/include"),
             "-I" + str(runtime / "vendor/json_include"), "-I" + sysconfig.get_path("include"),
             "-I" + str(pybind_headers(runtime))]

    @lru_cache(maxsize=2)
    def build(fixed=True):
        rule = "installed_fourth" if fixed else "historical"
        folder = root / rule
        folder.mkdir()
        name = "_r7_vector_retail_fourth" if fixed else "_r7_vector_historical_fourth"
        base = raw.read_text()
        split = "PYBIND11_MODULE(sts_env, m) {"
        if base.count(split) != 1:
            raise ValueError("Unexpected fourth-act binding template")
        wrapper = base.split(split)[0] + (reference.HERE / "binding.cpp.inc").read_text().replace("CURRENT_MODULE", name)
        rendered = reference.sources(fixed)
        observed = {key: content(value) for key, value in rendered.items()}
        if content(wrapper) != WRAPPERS[fixed] or observed != (RULES if fixed else {}):
            raise ValueError("Rendered fourth-act game sources differ from the Mac witness")
        members = subprocess.check_output(["ar", "t", str(core)], text=True).splitlines()
        if len(members) != len(set(members)) or any(Path(m).name != m for m in members):
            raise ValueError("Duplicate or unsupported Linux archive members")
        archive = folder / "libsts_fourth.a"
        shutil.copyfile(core, archive)
        replacements = {}
        commands = []
        def run(cmd):
            commands.append(cmd)
            subprocess.run(cmd, check=True)
        for basename, code in rendered.items():
            candidates = [m for m in members if m in (basename + ".o", Path(basename).stem + ".o") or m.endswith("_" + basename + ".o")]
            if len(candidates) != 1:
                raise ValueError(f"Expected one archive member for {basename}, got {candidates}")
            source = folder / basename
            source.write_text(code)
            obj = folder / candidates[0]
            headers = ["-include", "algorithm"] if source.name in {"BattleContext.cpp", "MonsterSpecific.cpp", "BattleScumSearcher2.cpp"} else []
            run([*flags, *headers, "-c", str(source), "-o", str(obj)])
            run(["ar", "rs", str(archive), str(obj)])
            replacements[obj.name] = obj
        if subprocess.check_output(["ar", "t", str(archive)], text=True).splitlines() != members:
            raise ValueError("Fourth-act archive membership changed")
        for member in members:
            actual = subprocess.check_output(["ar", "p", str(archive), member])
            baseline = subprocess.check_output(["ar", "p", str(core), member])
            if member in replacements:
                if actual != replacements[member].read_bytes() or actual == baseline:
                    raise ValueError(f"Fourth-act replacement differs: {member}")
            elif actual != baseline:
                raise ValueError(f"Fourth-act build modified unrelated member {member}")
        source = folder / "dispatch.cpp"
        source.write_text(wrapper)
        target = folder / (name + sysconfig.get_config_var("EXT_SUFFIX"))
        run([*flags, "-shared", str(source), str(archive), "-o", str(target)])
        sha = digest(target)
        module = import_elf(name, target, sha)
        receipt = write(folder, "LINUX_FOURTH.json", dict(
            profile=rule, module=name, wrapper_sha256=content(wrapper), source_hashes=observed,
            hand_registry_sha256=digest(registry), original_archive_sha256=digest(core),
            archive_sha256=digest(archive), extension_sha256=sha, file=str(target),
            replaced_members=sorted(replacements), all_members_checked=len(members), commands=commands))
        return module, digest(receipt)

    def signature(fixed, openmp=False):
        if openmp:
            raise ValueError("Requested a different fourth-act build; registered profile uses the serial ABI")
        return build(fixed)[1]

    reference.signature = signature
    reference.load = lambda fixed=True: build(fixed)[0]
    return root
