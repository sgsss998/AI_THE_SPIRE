from . import edition
from ..registered_liquid_return_family import geometry as parent
from ..registered_dagger_roster.integration import geometry_for
layout=geometry_for(edition,parent)
for_runtime,using,describe=layout.for_runtime,layout.using,layout.describe
signature,current,smoke_offset=layout.signature,layout.current,layout.smoke_offset
def tail(version):
    if version!=edition.interface_signature().action_version:raise ValueError('Unknown Liquid Memories action version')
    return parent.tail(edition.parent_edition.interface_signature().action_version)
