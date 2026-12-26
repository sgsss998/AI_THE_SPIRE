"""The Cleric allows cancelling a removal preview before the choice becomes permanent."""
from dataclasses import replace
from numbers import Integral
from experiments.grid_sources193 import session as old
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError


def install(engine):
    emit=engine._remove_publish
    previous=engine.step

    def publish(parent, v, phase, ids, *, complete=False):
        removal=getattr(engine,'_removal',None)
        if removal and removal.kind=='cleric' and not any(v[17:22]):
            if phase=='REMOVE_GRID' and not removal.selected and tuple(ids)==tuple(range(110,110+len(removal.positions))):
                return emit(parent,v,phase,ids,complete=True)
            if phase=='REMOVE_CONFIRM' and len(removal.selected)==1 and tuple(ids)==(172,):
                return emit(parent,v,phase,(172,173),complete=True)
            if phase=='REMOVE_LEAVE' and removal.final_map and tuple(ids)==(110,) and removal.final_map.state.vector[6]==5:
                return emit(parent,v,phase,ids,complete=True)
        return emit(parent,v,phase,ids,complete=complete)

    def advance(action,*,frame_id,action_version):
        with engine._lock:
            f=engine._current
            remove=getattr(engine,'_removal',None)
            if (not isinstance(action,Integral) or isinstance(action,bool) or action!=173 or not f or f.page!='REMOVE_CONFIRM' or
                    not remove or remove.kind!='cleric' or not f.supported_actions[173]):
                return previous(action,frame_id=frame_id,action_version=action_version)
            if f.frame_id!=frame_id or engine._raw is not remove.raw or engine._source._current is not remove.raw:
                raise StaleFrameError('Expired Cleric removal preview')
            if f.action_version!=action_version or len(remove.selected)!=1 or remove.raw.engine_steps!=engine._source._env.steps:
                raise InterfaceMismatch('Cleric removal preview belongs to a different decision')
            remove.selected=()
            return engine._remove_grid()

    engine._remove_publish=publish
    engine.step=advance
    return engine
