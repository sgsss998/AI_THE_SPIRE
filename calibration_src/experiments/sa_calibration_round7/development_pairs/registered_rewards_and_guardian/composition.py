"""Compose compatible R7 rules while preserving each parent's Gym and coordinate checks."""
from types import SimpleNamespace
from ..registered_dagger_roster.integration import geometry_for, gym_for


def compose(parent, rules):
    runtime, layout, gym = parent, parent.geometry, parent.SilentA20
    for wrap in rules:
        child = wrap(runtime)
        child.parent_edition = runtime
        layout, gym = geometry_for(child, layout), gym_for(child, gym)
        runtime = child

    def tail(version):
        if version != runtime.interface_signature().action_version:
            raise ValueError('Different action coordinates')
        return parent.geometry.tail(parent.interface_signature().action_version)

    geometry = SimpleNamespace(**dict(vars(layout), tail=tail))
    return runtime, geometry, gym
