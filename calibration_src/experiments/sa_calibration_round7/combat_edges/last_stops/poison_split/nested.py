from dataclasses import replace
from . import candidate as parent
from .descendants import NativeRows,attach
make_engine=parent.make_engine
TAG="+native-five-monster-positions"
class Session(parent.Session):
    @staticmethod
    def stamp(f):
        f=parent.Session.stamp(f)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(NativeRows(attach(parent.attach(parent.base.assemble(e))),e),e)
def interface_signature():
    return parent.base.version(parent.interface_signature(),make_session,TAG,("combat_edges/last_stops/poison_split/descendants.py","combat_edges/last_stops/poison_split/nested.py"))
