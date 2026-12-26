"""Reversible Cauldron columns follow the signed v76 engine, with its process and timing state in place."""
from ..... import process_room_and_chest as parent
from . import compose

BASE_HASH='41e05e018c4ab8841d9f4b023ced154ad1c0c821fb17db6ab3565d5ea3294184'
if parent.interface_signature().state_sha256!=BASE_HASH:raise RuntimeError('Expected the signed v76 parent')
edition=compose.wrap(parent)
map_return_parent=parent
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
