"""Check the existing Horn rule unchanged on the new 4b2 route through #1047."""
from ..registered_chests_and_transforms import edition as base
from ..registered_death_lifecycle import candidate as horn
runtime=horn.wrap(base)
runtime.parent_edition=base
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
