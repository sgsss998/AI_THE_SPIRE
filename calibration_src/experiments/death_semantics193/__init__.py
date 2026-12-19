from .session import SettledSession

def make_session(backing=None):
    from experiments.compact_decisions193 import DecisionEngine,DecisionSession,OpeningLegality,MapCountSession,InitialTurnCountsSession
    engine=DecisionEngine() if backing is None else backing
    inner=DecisionSession(engine)
    inner.pages=SettledSession(delegate=inner.pages._parent,backing=engine)
    return InitialTurnCountsSession(MapCountSession(OpeningLegality(inner)))
