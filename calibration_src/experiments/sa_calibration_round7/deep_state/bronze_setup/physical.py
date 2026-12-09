"""Replay a kernel battle proposal through every public confirmation required by Setup."""
from ..endgame_search.tournament import at,step,playable
def replay_battle(ed,seed,line,proposal,planner):
    e,s,f=at(ed,seed,line);actions=list(line)
    for expected,raws in proposal:
        if (planner.key(e._source._env)!=expected and f.page=='SETUP_HAND' and f.state.vector[28]==1
                and f.supported_actions[172]):
            f=step(s,f,172);actions.append(172)
        if planner.key(e._source._env)!=expected:return None
        for raw in raws:
            aid=next((a for a in playable(e,s,raw) if a is not None and f.supported_actions[a]),None)
            if aid is None:return None
            f=step(s,f,aid);actions.append(aid)
    return actions
