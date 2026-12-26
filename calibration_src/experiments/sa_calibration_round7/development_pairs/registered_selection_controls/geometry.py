from ..registered_dagger_roster.integration import geometry_for
from ..registered_inventory_controls.edition import geometry as parent
from . import edition
layout=geometry_for(edition,parent)
for_runtime,using,describe=layout.for_runtime,layout.using,layout.describe
signature,current,smoke_offset,tail=layout.signature,layout.current,layout.smoke_offset,layout.tail
