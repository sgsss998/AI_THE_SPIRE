from . import edition as narrow
panache_parent=narrow.edition
edition=narrow.with_parent(narrow.wide_parent)
make_engine,make_session=edition.make_engine,edition.make_session
interface_signature,checks=edition.interface_signature,edition.checks
