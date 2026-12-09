from . import current_base as parent
from ...double_split.candidate import wrap as seven
from ...selection_inventory.smoke_clock.candidate import wrap as clock
from ...oracles import living_relics
targets=seven(parent,living_relics)
active=clock(targets,targets.checks)
make_engine=active.make_engine
make_session=active.make_session
interface_signature=active.interface_signature
checks=active.checks
