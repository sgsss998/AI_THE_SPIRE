from dataclasses import replace
from ... import sentry_receipts as parent
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
from .session import install
TAG='+twenty-library-books-v1'

def make_engine(*,neow_curse_timing='settled'):
    return install(parent.make_engine(neow_curse_timing=neow_curse_timing))

class Session(Projection):
    def project(self,f):
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,tuple('bonfire_colorless/library/'+n for n in ('candidate.py','session.py','SILENT_POOLS.json')))
