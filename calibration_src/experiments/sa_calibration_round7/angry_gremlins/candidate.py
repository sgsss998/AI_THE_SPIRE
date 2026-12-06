from .. import targeted_hand_and_cage as parent
from . import session

make_engine=parent.make_engine
def make_session(engine=None):
    return session.attach(parent.make_session(engine))
