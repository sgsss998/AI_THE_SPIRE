from ..registered_dagger_roster.integration import geometry_for
from . import edition,exhaust,geometry as base_geometry
runtime=exhaust.wrap(edition)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
geometry=geometry_for(runtime,base_geometry)
