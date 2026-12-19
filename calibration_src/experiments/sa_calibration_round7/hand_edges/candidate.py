from .. import gifts_and_combat as parent
from .session import attach


make_engine=parent.make_engine


def make_session(engine=None):
    return attach(parent.make_session(engine))
