"""Build the three Neow kernel variants from the verified Linux archive."""
from pathlib import Path
import shutil
import subprocess

from linux_receipt import digest


VARIANTS = {
    "_neow_rules_step": "experiments/neow_rules_patch/module.cpp",
    "_neow_curse_card_order": "experiments/neow_reward_640/kernel.cpp",
    "_neow_transform_two": "experiments/neow_transform_two193/module.cpp",
}


def kernel(runtime, name, reference, output, core, compiler, includes):
    hashes = reference["original_source_hashes"]
    upstream = "vendor/sts_lightspeed/src/game/GameContext.cpp"
    original = runtime / upstream
    if digest(original) != hashes[upstream]:
        raise ValueError(f"Unexpected upstream GameContext.cpp for {name}")
    dest = output / name
    dest.mkdir()
    source = dest / "GameContext.cpp"
    shutil.copyfile(original, source)
    delta = Path(__file__).with_name("variant_patches") / f"{name}.patch"
    subprocess.run(["patch", "--batch", "--forward", "-i", str(delta.resolve())],
                   cwd=dest, check=True)
    expected = next(sha for rel, sha in hashes.items() if rel.startswith("experiments/") and rel.endswith("/GameContext.cpp"))
    if digest(source) != expected:
        raise ValueError(f"Patched {name} source differs from the validated game rules")
    members = subprocess.check_output(["ar", "t", str(core)], text=True).splitlines()
    candidates = [member for member in members if member.rsplit("/", 1)[-1] in
                  ("GameContext.cpp.o", "GameContext.o", "src_game_GameContext.cpp.o")]
    if len(candidates) != 1 or len(set(members)) != len(members):
        raise ValueError(f"Ambiguous GameContext member in Linux archive: {candidates}")
    member = candidates[0]
    if Path(member).name != member:
        raise ValueError(f"Unsupported ar member layout: {member}")
    obj = dest / member
    compile_command = [compiler, "-std=c++17", "-O3", "-DNDEBUG", "-fPIC", "-Wno-shift-count-overflow",
                       *["-I" + str(i) for i in includes], "-c", str(source), "-o", str(obj)]
    subprocess.run(compile_command, check=True)
    lib = dest / "libsts_core.a"
    shutil.copyfile(core, lib)
    subprocess.run(["ar", "rs", str(lib), str(obj)], check=True)
    if subprocess.check_output(["ar", "t", str(lib)], text=True).splitlines() != members:
        raise ValueError("Variant archive membership changed")
    object_members = [m for m in members if m not in ("__.SYMDEF", "__.SYMDEF SORTED")]
    for m in object_members:
        old_data = subprocess.check_output(["ar", "p", str(core), m])
        new_data = subprocess.check_output(["ar", "p", str(lib), m])
        if m == member:
            if new_data != obj.read_bytes() or new_data == old_data:
                raise ValueError(f"Compiled {member} did not replace the original archive member")
        elif new_data != old_data:
            raise ValueError(f"Unexpected changed member {m}")
    return lib, {"source_sha256": digest(source), "base_archive_sha256": digest(core),
                 "linux_archive_sha256": digest(lib), "replacement_member": member,
                 "members_compared": len(object_members), "compile_command": compile_command}
