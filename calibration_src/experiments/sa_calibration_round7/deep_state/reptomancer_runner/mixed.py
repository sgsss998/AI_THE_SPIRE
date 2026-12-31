"""Integration fixture with the actual held-card/potion module outside the signed dagger geometry."""
from ..reptomancer_seven import edition as parent
from ...bonfire_colorless.mixed_hand.candidate import wrap
runtime=wrap(parent,parent.checks)
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
