"""Integration test entry with both the physical list and the independent escape timer."""
from . import runtime
from ..selection_inventory.smoke_clock.candidate import wrap
wrapped=wrap(runtime,runtime.checks)
make_engine=wrapped.make_engine
make_session=wrapped.make_session
interface_signature=wrapped.interface_signature
checks=wrapped.checks
