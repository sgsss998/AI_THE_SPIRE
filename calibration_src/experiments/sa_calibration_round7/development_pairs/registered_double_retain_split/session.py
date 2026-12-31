"""Use the recorded end turn when optional, empty retention separates it from both large slime splits."""
from ..retail_combat.retained_split import retained_menu,decision_pages
from ..registered_split_discard.session import same_move
from ..registered_child_split_lifecycle import lineage
from ..registered_three_shapes.position import read
from ...double_split import session as split

def install_engine(engine):return engine

def install(owner):
    pages=decision_pages(owner)
    parent=pages._publish
    engine=pages._backing
    seven=owner
    while seven is not None and type(seven) is not split.SevenPositions:
        seven=next((vars(seven)[key] for key in ('delegate','base','owner','_owner') if key in vars(seven)),None)
    if seven is None:raise ValueError('Seven-position physical projector missing')
    pending=None
    def publish(frame):
        nonlocal pending
        last,pending=pending,None
        action=getattr(pages,'_last_action',None)
        before=pages._source
        raw=engine._raw
        v=frame.state.vector
        if (frame.done or frame.page!='DELEGATED' or v[4:9]!=(1,20,9,1,7) or frame.action_gaps
            or frame.policy_mask!=frame.supported_actions or raw is not engine._source._current or raw.engine_steps!=frame.engine_steps):
            return parent(frame)
        if last and action==172 and before is last[0] and before.engine_steps+1==frame.engine_steps and seven.public is not None:
            rows=split.first.HOUSE.ROWS(v)
            if tuple(r[0] for r in rows)==(*split.MEDIUM,0) and same_move(last[1],last[2],engine._source._env):
                # Public actors still include the retired Boss. The original confirmed button ends the pending turn.
                ghosts=split.layout(None,seven.public,frame,rows,170)
                prior_rows=split.first.HOUSE.ROWS(seven.public.state.vector)
                if (ghosts and tuple(r[0] for r in prior_rows)==(*split.first.LARGE[:1],split.first.HOUSE.PARENT,split.first.LARGE[1],0,0)
                    and not any(v[17:22]) and split.first.DOME not in v[32:112:2] and prior_rows[0][6] and prior_rows[2][6]):
                    stream=lineage.Sequence(last[3])
                    for _ in range(5):stream.integer(100)
                    if tuple(read(engine)['ai'])==stream.state():
                        seven.ghosts=(lineage.retirement(0,prior_rows[0],last[3]),ghosts[1],lineage.retirement(1,prior_rows[2],last[3]))
        out=parent(frame)
        if (action!=170 or before is None or not before.supported_actions[170] or before.engine_steps+1!=frame.engine_steps
            or before.state.vector[3:10]!=v[3:10] or before.state.vector[902]!=v[902]
            or before.state.vector[993:1253]!=v[993:1253] or not frame.supported_actions[172]):
            return out
        menu=retained_menu(engine,frame)
        if menu is None or menu[1]:return out
        bind=next((b for b in raw.bindings if b.operation=='confirm_hand_selection' and b.policy_id==172 and b.simulator_id==145),None)
        if bind is not None:pending=frame,engine._source._env.clone(),bind.simulator_id,read(engine)['ai']
        return out
    pages._publish=publish
    return owner
