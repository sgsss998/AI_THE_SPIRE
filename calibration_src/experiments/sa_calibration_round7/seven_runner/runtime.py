"""Independent v46 pre-integration target. Production editions can re-export the same wrapper over their signed parent."""
from .. import targeted_hand_and_cage as parent
from ..double_split import candidate
from ..oracles import targeted_hand
wrapped=candidate.wrap(parent,targeted_hand)
make_engine=wrapped.make_engine
make_session=wrapped.make_session
interface_signature=wrapped.interface_signature
checks=wrapped.checks
