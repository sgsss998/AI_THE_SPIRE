from ..registered_bell_hand_and_rewards import edition as calibrated
from ..natural_act_four.darkling_intent import candidate as darkling
from . import candidate

attacks=darkling.wrap(calibrated)
edition=candidate.wrap(attacks)
make_engine=edition.make_engine
make_session=edition.make_session
checks=edition.checks
interface_signature=edition.interface_signature
