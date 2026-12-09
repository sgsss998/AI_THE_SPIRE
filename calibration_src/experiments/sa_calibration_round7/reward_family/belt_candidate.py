from .. import physical_draw_and_shop as parent
from ..event_leave import session as leave
from . import ordinary_belt as belt


class Setup(belt.OrdinaryBeltMixin, parent.parent.Setup):
    pass


class Engine(parent.parent.Engine):
    setup_class = Setup


def make_engine(*, neow_curse_timing="settled"):
    selections = parent.parent.parent
    base = selections.parent
    engine = base.configure(Engine(neow_curse_timing=neow_curse_timing))
    engine = selections.extra.install(base.install_shop(base.install_bottle(engine)))
    return leave.install(parent.orrery.install(engine))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    session = parent.make_session(engine)
    publish = session._publish

    def project(frame):
        session._public = belt.project(leave.project(publish(frame), engine), engine)
        return session._public

    session._publish = project
    return session
