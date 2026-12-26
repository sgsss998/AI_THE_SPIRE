from dataclasses import replace
from ... import combat_instances as parent
from .. import session as stock
from . import session as extra

def make_engine(**kwargs):return extra.install(stock.install(parent.make_engine(**kwargs)))
class Session(parent.Session):
    def stamp(self,frame):
        f=extra.project(super().stamp(frame),self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+'+r7-checked-extra-stock'))
def make_session(engine=None):
    if engine is None:engine=make_engine()
    owner=parent.attach_descendants(parent.attach_choices(parent.assemble(engine)))
    return parent.GremlinTargets(Session(parent.NativeRows(owner,engine),engine),engine)
