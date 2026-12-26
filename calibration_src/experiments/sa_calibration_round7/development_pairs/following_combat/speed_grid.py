"""Use or drop the real Speed Potion while a physical Secret Weapon grid is open."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_colorless.mixed_hand import secret_belt as old
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies

TAG = '+speed-on-secret-weapon-v1'
inspect = _local_dependencies(old.controls, KNOWN={'SPEED_POTION'})


def controls(engine, frame):
    if frame.page != old.weapon.GRID:
        return None
    held = {i for i, value in enumerate(frame.state.vector[17:22]) if value}
    if any(old.POT.get(frame.state.vector[17+i]) != 'SPEED_POTION' for i in held):
        return None
    checked = inspect(engine, frame)
    if not checked:
        return None
    slots = engine._r7_skill_grid[2]
    if any(old.weapon.choice_action(i) != 110+i for i in range(len(slots))):
        return None
    drops, complete = checked
    assert drops == {105+i for i in held}
    return drops | {70+i for i in held}, complete


class Speed:
    @staticmethod
    def apply(env, step, task, slot, wire, drink, target):
        if not drink or target is not None or old.POT[wire] != 'SPEED_POTION':
            raise ValueError('A self potion, its physical belt slot and an open grid are required')
        return old.ancient.Kernel.apply(env, step, task, slot, wire, drink)


# This earlier installer separates the already-checked discards from drinks. Its last
# dispatch receives a target argument; for this item's physical operation it must be absent.
install = _local_dependencies(old.install, controls=controls, poison=SimpleNamespace(Kernel=Speed))


def wrap(parent):
    def make_engine():
        return install(parent.make_engine())
    class Public(Projected):
        def project(self,f):
            return replace(f, state=replace(f.state, state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e = make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,('development_pairs/following_combat/speed_grid.py',))
    return SimpleNamespace(__name__=parent.__name__+'.speed_grid', make_engine=make_engine,
                           make_session=make_session, interface_signature=signature, checks=parent.checks)
