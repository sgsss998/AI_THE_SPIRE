from ....deep_state.historical_routes.current.build_paths.panache.wide.compose import wrap
from . import map_entry as panache_parent
edition=wrap(panache_parent,panache_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
