from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ... import process_room_and_chest as base
from ...late_shops.courier.training import candidate as process
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from . import matching,elite_bowl
TAG='+observed-matching-parties-v1'
def wrap(parent):
    def make_engine(**kw):return matching.install(parent.make_engine(**kw))
    class Public(Projected):
        def project(self,frame):return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,('development_pairs/discovery_mechanics/matching.py','development_pairs/discovery_mechanics/match_edition.py'))
    return SimpleNamespace(__name__=parent.__name__+'.matching',make_engine=make_engine,make_session=make_session,interface_signature=signature,checks=parent.checks)
parent=wrap(elite_bowl.wrap(base.potions))
edition=process.wrap(parent,parent.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
