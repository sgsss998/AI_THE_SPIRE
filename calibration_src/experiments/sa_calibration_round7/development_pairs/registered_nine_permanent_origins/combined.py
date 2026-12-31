"""Apply the independently versioned permanent-choice rules in their documented order."""
from . import source,forge_edition,bonfire_edition,astro_edition,augment_edition,duplicate_edition
from ..registered_dagger_roster import integration
RULES=(forge_edition.wrap,bonfire_edition.wrap,astro_edition.wrap,augment_edition.wrap,duplicate_edition.wrap)
def wrap(parent):
    for rule in RULES:parent=rule(parent)
    return parent
runtime=source.parent
geometry=runtime.geometry
SilentA20=runtime.SilentA20
for make in RULES:
    runtime=make(runtime)
    geometry=integration.geometry_for(runtime,geometry)
    SilentA20=integration.gym_for(runtime,SilentA20)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
parent_edition=runtime.parent_edition
