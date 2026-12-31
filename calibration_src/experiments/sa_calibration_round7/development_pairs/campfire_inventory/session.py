"""Bind campfire selection to physical deck slots, cancellation and the visible potion belt."""
from dataclasses import replace
from experiments.wing_removal_640.session import current_deck
from ...grids.session import Picker,POTION,positions
from ...smith_shift.session import quoted

DISCARD_ONLY=frozenset(POTION[name]+1 for name in (
    'FEAR_POTION','FIRE_POTION','BLOCK_POTION','FLEX_POTION','SNECKO_OIL','POISON_POTION',
    'ESSENCE_OF_STEEL','CUNNING_POTION','EXPLOSIVE_POTION','REGEN_POTION','ANCIENT_POTION',
    'CULTIST_POTION','WEAK_POTION','BLESSING_OF_THE_FORGE','SMOKE_BOMB','COLORLESS_POTION','SKILL_POTION'))
GAPS={'occupied_smith_inventory_controls_not_exhaustively_checked','remaining_grid_potion_or_rest_cancel'}

def install(engine):
    listing=engine._r7_grid_list
    previous=engine.step
    def publish(p):
        f=listing(p)
        if (f.page not in ('PERMANENT_CARD_GRID','PERMANENT_CARD_PREVIEW') or len(f.action_gaps)!=1
                or f.action_gaps[0] not in GAPS or f is not engine._current or p is not engine._r7_picker
                or p is not getattr(engine,'_shifted_grid',None) or p.label!='REST' or p.task!=3 or p.mapped is not None):
            return f
        raw=p.raw
        belt=f.state.vector[17:22]
        if (raw is not engine._source._current or raw is not engine._raw or raw.engine_steps!=f.engine_steps
                or raw.state.vector[17:22]!=belt or set(belt)-{0}-DISCARD_ONLY):return f
        slots={i for i,wire in enumerate(belt) if wire}
        if any(not raw.backend_mask[75+i] or not any(b.policy_id==105+i and b.simulator_id==75+i for b in raw.bindings) for i in slots):
            return f
        size=len(p.positions)
        if (p.selectable!=tuple(range(size)) or f.state.vector[2684:2684+size]!=tuple(203+i for i in p.positions)
                or positions(engine,p.base,raw,p.cards,3)!=p.positions):return f
        controls={105+i for i in slots}|{173}
        controls.update(range(110,110+size) if p.selected is None else [172])
        if controls!={i for i,on in enumerate(f.supported_actions) if on}:return f
        engine._current=replace(f,policy_mask=f.supported_actions,action_gaps=())
        return engine._current
    def advance(action_id,*,frame_id,action_version):
        with engine._lock:
            f=engine._current
            restore=quoted(engine,f,engine._raw,action_id) if f is not None and engine._raw is engine._source._current else False
            if restore:
                fire=engine._source._env.clone()
                cards=current_deck(engine)
            result=previous(action_id,frame_id=frame_id,action_version=action_version)
            if not restore or result.page!='PERMANENT_UPGRADE_GRID':return result
            old=getattr(engine,'_upgrade',None)
            raw=engine._raw
            if (old is None or old.raw is not raw or raw is not engine._source._current or old.base.engine_steps!=f.engine_steps+1
                    or old.selected is not None or old.next_map is not None or current_deck(engine)!=cards
                    or result.state.vector[:6]!=f.state.vector[:6] or result.state.vector[16:26]!=f.state.vector[16:26]
                    or result.state.vector[32:322]!=f.state.vector[32:322]):return result
            rows=positions(engine,old.base,raw,cards,3)
            if not rows or rows!=old.positions:return result
            picker=Picker(3,'REST',f,old.base,raw,cards,rows,tuple(range(len(rows))))
            engine._upgrade=None
            engine._r7_picker=engine._shifted_grid=picker
            engine._shifted_fire=fire
            return engine._r7_grid_list(picker)
    engine._r7_grid_list=publish
    engine.step=advance
    return engine
