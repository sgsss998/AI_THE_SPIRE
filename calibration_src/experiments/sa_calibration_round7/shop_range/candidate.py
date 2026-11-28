from dataclasses import replace
from .. import linked_treasures as parent
from .session import install, project

TAG='+r7-independent-shop-stock'
def make_engine(**kwargs):return install(parent.make_engine(**kwargs))
class Session(parent.Session):
    def stamp(self,frame):
        f=project(super().stamp(frame),self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    if engine is None:engine=make_engine()
    return Session(parent.assemble(engine),engine)
