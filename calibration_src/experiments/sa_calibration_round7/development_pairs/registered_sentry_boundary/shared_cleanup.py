"""Remove a verified dead actor's remaining poison in the caller's live physical slot."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_enemy_exits.session import build

@lru_cache
def editor():
    with TemporaryDirectory() as folder:
        return build(folder, Path(__file__).with_name('cleanup.cpp'), '_verified_dead_poison')

def clear_dead_poison(env, slot, kind, max_hp, stacks):
    return editor().clear_dead_poison(env, int(slot), int(kind), int(max_hp), int(stacks))
