from . import candidate
from ..registered_family_candidate import geometry as parent
from ..registered_dagger_roster.integration import geometry_for
layout=geometry_for(candidate.runtime,parent)
for_runtime,using,describe=layout.for_runtime,layout.using,layout.describe
signature,current,smoke_offset=layout.signature,layout.current,layout.smoke_offset
tail=parent.tail
