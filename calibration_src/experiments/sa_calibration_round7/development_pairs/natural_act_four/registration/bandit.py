from ...registered_bandit_mask_loot import edition as parent
from ..composition import wrap
edition=wrap(parent)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
