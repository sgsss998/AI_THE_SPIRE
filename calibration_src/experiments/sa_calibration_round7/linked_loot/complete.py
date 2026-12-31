from dataclasses import replace
from . import candidate as purse,bottle
from .chests import ChestMixin

TAG='+linked-chest-relic-choices-v1'
class Setup(ChestMixin,purse.Setup):pass
class Engine(purse.Engine):setup_class=Setup
def make_engine(**kw):return bottle.install(purse.parent.parent.parent.configure(Engine(**kw)))
class Session(purse.Session):
    def stamp(self,frame):
        f=bottle.project(super().stamp(frame),self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(purse.parent.parent.parent.assemble(engine),engine)
def interface_signature():
    return purse.parent.parent.parent.version(purse.interface_signature(),make_session,TAG,('linked_loot/chests.py','linked_loot/bottle.py','linked_loot/complete.py'))
