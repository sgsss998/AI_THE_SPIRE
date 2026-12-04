"""Reproduce all 132 original commands with both the wheel and discard-grid object bindings."""
from ..registered_wheel_damage_timing.controls import wrap
from .run import compare, edition, HERE

if __name__=='__main__':
    compare.suite(edition,HERE,(wrap,)).run(23)
