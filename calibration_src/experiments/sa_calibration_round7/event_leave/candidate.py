from dataclasses import replace
from .. import combat_instances as runtime
from .session import install,project
def make_engine(**kwargs):return install(runtime.make_engine(**kwargs))
class Session(runtime.Session):
    def stamp(self,f):
        f=project(super().stamp(f),self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+'+r7-settled-event-controls'))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=runtime.attach_descendants(runtime.attach_choices(runtime.assemble(engine)))
    return runtime.GremlinTargets(Session(runtime.NativeRows(owner,engine),engine),engine)
