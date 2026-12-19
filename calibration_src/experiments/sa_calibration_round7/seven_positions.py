"""Seven physical monster slots and the full set of card and potion targets."""
from . import sources_and_offers as parent
from .double_split.candidate import wrap
from .oracles import living_relics as parent_checks

edition=wrap(parent,parent_checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
