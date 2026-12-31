"""Coffee Dripper's shifted smith grid with the original, discard-only Fear Potion."""
from dataclasses import replace
from ...grids.session import POTION

FEAR = POTION['FEAR_POTION'] + 1
GAP = 'occupied_smith_inventory_controls_not_exhaustively_checked'

def install(engine):
    previous = engine._r7_grid_list
    def publish(picker):
        frame = previous(picker)
        if (frame.page != 'PERMANENT_CARD_GRID' or frame.action_gaps != (GAP,)
                or picker is not getattr(engine, '_shifted_grid', None) or picker is not engine._r7_picker
                or picker.label != 'REST' or picker.task != 3 or picker.selected is not None
                or picker.mapped is not None or frame is not engine._current):
            return frame
        raw = picker.raw
        if raw is not engine._source._current or raw is not engine._raw or raw.engine_steps != frame.engine_steps:
            return frame
        values = frame.state.vector
        belt = values[17:22]
        if set(belt) - {0, FEAR} or FEAR not in belt or belt != raw.state.vector[17:22]:
            return frame
        slots = {j for j,n in enumerate(belt) if n}
        if any(not raw.backend_mask[75+j] or not any(
                b.policy_id == 105+j and b.simulator_id == 75+j for b in raw.bindings) for j in slots):
            return frame
        size = len(picker.positions)
        if (tuple(range(size)) != picker.selectable or values[2684:2684+size] != tuple(203+j for j in picker.positions)
                or {i for i,ok in enumerate(frame.supported_actions) if ok}
                != {173} | {105+j for j in slots} | set(range(110,110+size))):
            return frame
        engine._current = replace(frame, policy_mask=frame.supported_actions, action_gaps=())
        return engine._current
    engine._r7_grid_list = publish
    return engine
