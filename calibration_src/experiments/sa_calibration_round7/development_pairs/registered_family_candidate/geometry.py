"""Apply each signed public layout in the same order as the corresponding rules."""
from ..registered_joint_boundaries import policy_geometry as parent
from ..registered_dagger_roster.integration import geometry_for
from . import edition

slime = geometry_for(edition.slime,parent)
reward = geometry_for(edition.reward,slime)
layout = geometry_for(edition.runtime,reward)
for_runtime, using, describe = layout.for_runtime, layout.using, layout.describe
signature, current, smoke_offset = layout.signature, layout.current, layout.smoke_offset

def tail(version):
    if version != edition.interface_signature().action_version:
        raise ValueError('Unexpected registered action coordinates')
    return parent.tail(edition.parent.interface_signature().action_version)
