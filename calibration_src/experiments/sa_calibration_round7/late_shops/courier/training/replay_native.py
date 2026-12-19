from ....wall.verify import step,legal,unique_ack,invocations
from ....selection_inventory.smoke_clock.native import natural_wait as original_wait
from .receipts import smoke_frame
from . import geometry

def natural_wait(prior,following,frame,**kwargs):
    return original_wait(prior,following,smoke_frame(frame),**kwargs)

def retail_replay(journal, calls, *, seed, session_factory, compare_frame,
                  engine_factory, inspect_before=None, map_input, watch=range(30,35)):
    engine = engine_factory()
    session = session_factory(engine)
    frame = session.reset(seed)
    frames, rows, first_diff, stop = {}, [], None, None
    smoke_receipt=None;intervening=[]
    for pos, row in enumerate(journal):
        i = row["index"]
        before = compare_frame(engine, frame, row["before"])
        aid, binding = map_input(row, frame, engine)
        entry = dict(index=i, command=row["command"], floor=int(frame.state.vector[3]), page=frame.page,
                     offered=legal(frame), retail_legal=row["legal"], public_action=aid, before=before,
                     original_before_hash=row["before"]["raw_hash"], original_after_hash=row["after"]["raw_hash"])
        rows.append(entry)
        if inspect_before is not None:
            entry["action_review"] = inspect_before(frame, engine, row)
        if before and not first_diff and set(before)-{"page"}:
            first_diff = dict(index=i, phase="before", fields=before)
        if aid is None:
            later = compare_frame(engine, frame, row["after"])
            ack = unique_ack(row) and not later
            if (not ack and unique_ack(row) and set(later)=={"page"} and pos+1 < len(journal)):
                following = journal[pos+1]
                ack = (unique_ack(following) and row["after"]["raw_hash"]==following["before"]["raw_hash"]
                       and not compare_frame(engine, frame, following["after"]))
            if not ack:
                stop = dict(index=i, reason="unmapped_retail_input", binding=binding)
            else:
                entry["status"] = "presentation_ack"
        elif aid not in legal(frame):
            stop = dict(index=i, reason="action_missing", action=aid, binding=binding)
        else:
            frame = step(session, frame, aid)
            entry["status"] = "executed"
            for seq, raw_invocation in invocations.received(row, calls):
                extra, detail = invocations.binding(row, raw_invocation, frame, engine)
                if extra not in legal(frame):
                    stop = dict(index=i, reason="additional_action_missing", action=extra, binding=detail)
                    break
                frame = step(session, frame, extra)
                entry.setdefault("incidental_actions", []).append((seq,extra))
        if not stop and entry.get('status')=='executed' and len(frame.supported_actions)==224:
            cmd=row['command'];gs=row['before']['raw']['game_state'];parts=cmd.split()
            is_smoke=(len(parts)==3 and parts[:2]==['potion','use'] and parts[2].isdigit()
                      and int(parts[2])<len(gs.get('potions',[])) and gs['potions'][int(parts[2])]['id'].replace(' ','').lower()=='smokebomb')
            if is_smoke:
                smoke_receipt=dict(command=cmd,before=row['before']['raw'],after=row['after']['raw']);intervening=[]
            if frame.supported_actions[223] and smoke_receipt:
                automatic=natural_wait(row['before']['raw'],row['after']['raw'],frame,smoke_receipt=smoke_receipt,
                                       intervening_commands=tuple(intervening),clock=row.get('escape_clock'))
                if automatic:
                    review=entry.get('action_review',{})
                    if 223 in review.get('unmatched_model_actions',[]):
                        review['unmatched_model_actions'].remove(223)
                        review['automatic_elapsed_controls']=[223]
                    frame=step(session,frame,223)
                    entry['automatic_elapsed']=automatic
                    entry.setdefault('incidental_actions',[]).append(('original_elapsed_no_command',223))
                    smoke_receipt=None;intervening=[]
            if smoke_receipt and not is_smoke:intervening.append(cmd)
            if not frame.state.vector[geometry.smoke_offset(geometry.current())]:smoke_receipt=None;intervening=[]
        if stop:
            stop.update(floor=entry["floor"], page=frame.page, offered=legal(frame), gaps=list(frame.action_gaps))
            entry["status"] = "stopped"
            break
        after = compare_frame(engine, frame, row["after"])
        entry["after"] = after
        if after and not first_diff and set(after)-{"page"}:
            first_diff = dict(index=i, phase="after", fields=after)
        if i in watch:
            frames[i] = frame
    return dict(rows=rows, completed_inputs=sum(q["status"]!="stopped" for q in rows),
                total_original_inputs=len(journal), first_substantive_difference=first_diff, stop=stop), frames


