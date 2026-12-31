"""Combine the signed reward and slime corrections before the fixed model projection."""
from ..registered_bowl_following import core_entry as rewards
from ..registered_specimen_discard import core_entry as discard
from ..registered_specimen_discard.descendants import core_entry as split

core = split.wrap(discard.wrap(rewards))
TAG = split.TAG
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
