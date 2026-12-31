from ..three_key_endgame import dream_edition as parent
from . import session
edition=session.wrap(parent)
make_engine,make_session=edition.make_engine,edition.make_session
interface_signature,checks=edition.interface_signature,edition.checks
