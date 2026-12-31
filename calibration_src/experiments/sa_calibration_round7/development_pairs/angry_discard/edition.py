from ..angry_deaths.edition import core as parent, process, returned
from .candidate import wrap
core = wrap(parent)
map_return_parent = process.wrap(core, core.checks)
edition = returned(map_return_parent,map_return_parent.interface_signature())
make_engine, make_session = edition.make_engine, edition.make_session
interface_signature, checks = edition.interface_signature, edition.checks
