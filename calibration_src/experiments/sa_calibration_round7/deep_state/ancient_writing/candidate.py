from ..box_rewards import after_f16 as parent
from .session import install
def make_engine():return install(parent.make_engine())
def make_session(engine=None):return parent.make_session(make_engine() if engine is None else engine)
