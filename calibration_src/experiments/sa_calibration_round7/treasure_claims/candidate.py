from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import city_rewards as base
from .session import TreasureMixin,project

TAG='+r7-linked-treasure-receipts'

class Setup(TreasureMixin,base.Setup):pass
class Engine(base.Engine):setup_class=Setup
make_engine=_local_dependencies(base.make_engine,Engine=Engine)

class Session(base.Session):
    def _publish(self,frame):
        result=project(super()._publish(frame),self.engine)
        self._public=replace(result,state=replace(result.state,state_version=result.state.state_version+TAG))
        return self._public

make_session=_local_dependencies(base.make_session,make_engine=make_engine,Session=Session)

def interface_signature():
    return base.parent.parent.version(base.interface_signature(),make_session,TAG,('treasure_claims/session.py','treasure_claims/candidate.py','shop_range/followup/effects.py','shop_range/followup/physical.cpp'))
