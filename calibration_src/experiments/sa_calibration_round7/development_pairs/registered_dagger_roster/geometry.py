from ..registered_unified_candidate import geometry as parent
from . import edition
from .integration import geometry_for
layout=geometry_for(edition,parent)
for_runtime,using,describe=layout.for_runtime,layout.using,layout.describe
signature,current,smoke_offset,tail=layout.signature,layout.current,layout.smoke_offset,layout.tail
