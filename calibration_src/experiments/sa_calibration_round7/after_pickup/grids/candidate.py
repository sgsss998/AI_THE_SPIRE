from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ... import city_claims as parent
from .session import CarriedGridMixin

class Engine(CarriedGridMixin,parent.Engine):pass
def make_engine():return _local_dependencies(parent.make_engine,build=_local_dependencies(parent.build,Engine=Engine))()
def make_session(engine=None):return parent.make_session(make_engine() if engine is None else engine)
