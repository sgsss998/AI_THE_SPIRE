"""Expose the physical two-hit Darkling Chomp in its existing visible intent field."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from ....bonfire_offerings import Session
from ....death_family.thief_rewards.observation.build import build
from ....opening_inventory import version

TAG = '+darkling-visible-chomp-count-v1'
PATHS = tuple('development_pairs/natural_act_four/darkling_intent/' + f for f in ('candidate.py', 'moves.cpp'))
MONSTER = schema()['enums']['MonsterId']['DARKLING'] + 1
ATTACK = schema()['enums']['Intent']['ATTACK'] + 1
BASES = tuple(range(993, 1253, 52))


@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as folder:
        return build(folder, Path(__file__).with_name('moves.cpp'), '_r7_natural_darkling_chomp')


def project(frame, engine):
    v = frame.state.vector
    if not frame.done and v[7] and any(v[i] == MONSTER and v[i + 7] == ATTACK for i in BASES):
        corrected = list(v)
        for slot, monster, hp, max_hp in reader().read(engine._source._env, frame.engine_steps):
            if slot >= len(BASES):
                raise InterfaceMismatch('Darkling intent outside supported physical slots')
            start = BASES[slot]
            if (monster, hp, max_hp) != v[start:start + 3]:
                raise InterfaceMismatch('Physical enemy and public Darkling intent disagree')
            if v[start + 7] == ATTACK:
                if v[start + 9] not in (1, 2):
                    raise InterfaceMismatch('Unexpected Darkling Chomp attack count')
                corrected[start + 9] = 2
        v = tuple(corrected)
    return replace(frame, state=replace(frame.state, vector=v, state_version=frame.state.state_version + TAG))


def wrap(parent):
    base = parent.interface_signature()
    if (base.observation_dimension, base.actions) != (3652, 224):
        raise InterfaceMismatch('Darkling Chomp requires the signed S3652/A224 layout')

    class Public(Session):
        def project(self, frame):
            return project(frame, self.engine)

    def make_session(engine=None):
        e = parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e), e)

    def strip(f):
        label = f.state.state_version
        if not label.endswith(TAG):
            raise InterfaceMismatch('Expected the Darkling Chomp state version')
        return replace(f, state=replace(f.state, state_version=label.removesuffix(TAG)))

    @lru_cache(maxsize=1)
    def signature():
        return version(base, make_session, TAG, PATHS)

    def audit_transition(before, action, after):
        return parent.checks.audit_transition(strip(before), action, strip(after))

    return SimpleNamespace(make_engine=parent.make_engine, make_session=make_session, interface_signature=signature,
                           checks=SimpleNamespace(audit_frame=lambda f: parent.checks.audit_frame(strip(f)), audit_transition=audit_transition),
                           __file__=__file__, __name__=parent.__name__+'.darkling_chomp')
