"""Expose each permanent card that Ancient Writing can remove, preserving its physical occurrence."""
from ...grids import session as grid

def offered(engine,frame,control):
    if control!=110 or not frame or frame.page!='DELEGATED' or frame.done:return False
    source=engine._raw;v=frame.state.vector
    return (source is engine._source._current and grid.bound(source) and source.engine_steps==frame.engine_steps
            and v[4:10]==(2,20,1,0,3,grid.EVENT['ANCIENT_WRITING'])
            and v[322:328]==(8,0,0,0,0,1) and frame.supported_actions[control]
            and grid.DOLL not in v[32:112:2] and not set(grid.BOTTLES).intersection(v[32:112:2])
            and any((b.policy_id,b.simulator_id,b.choice_row,b.operation)==(110,81,0,'choose_event_option') for b in source.bindings))

def install(engine):
    previous=engine.step
    def step(action_id,*,frame_id,action_version):
        with engine._lock:
            before=engine._current
            opening=offered(engine,before,action_id)
            cards=grid.current_deck(engine) if opening else None
            active=getattr(engine,'_r7_picker',None)
            selected=(before is not None and before.page=='PERMANENT_CARD_GRID' and active is not None
                      and active.label=='ANCIENT_WRITING' and isinstance(action_id,grid.Integral)
                      and 0<=action_id<grid.ACTION_COUNT and grid.choice_slot(action_id) is not None)
            after=previous(action_id,frame_id=frame_id,action_version=action_version)
            if selected and after.page=='PERMANENT_CARD_PREVIEW':
                # BackToBasics opens the basic grid, with no upgrade, transform or purge preview.
                return previous(172,frame_id=after.frame_id,action_version=action_version)
            if not opening or after.page!='GRID_UNVERIFIED':return after
            v,w=before.state.vector,after.state.vector
            if (w[:6]!=v[:6] or w[12:26]!=v[12:26] or w[32:322]!=v[32:322]
                    or grid.current_deck(engine)!=cards or after.engine_steps!=before.engine_steps+1):return after
            slots=grid.positions(engine,after,engine._raw,cards,4)
            if not slots:return after
            p=grid.Picker(4,'ANCIENT_WRITING',before,after,engine._raw,cards,slots,tuple(range(len(slots))))
            engine._r7_picker=p
            return engine._r7_grid_list(p)
    engine.step=step
    return engine
