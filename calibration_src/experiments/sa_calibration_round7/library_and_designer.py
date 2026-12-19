"""Bind the Library's twenty original cards, the Designer's menu, and potion slots at the Living Wall."""
from dataclasses import replace
from . import verified_boss_and_prices as parent
from .deep_state.designer import session as designer
from .bonfire_colorless.library import session as library
from .bonfire_colorless.wall_belt import session as wall
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-library-and-designer-v57"


def make_engine(*,neow_curse_timing="settled"):
    engine=parent.make_engine(neow_curse_timing=neow_curse_timing)
    return library.install(wall.install(designer.install(engine)))


class Session(Projected):
    def project(self,frame):
        f=designer.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    files=("library_and_designer.py","deep_state/designer/session.py","bonfire_colorless/library/session.py",
           "bonfire_colorless/library/SILENT_POOLS.json","bonfire_colorless/wall_belt/session.py")
    return version(parent.interface_signature(),make_session,TAG,files)
