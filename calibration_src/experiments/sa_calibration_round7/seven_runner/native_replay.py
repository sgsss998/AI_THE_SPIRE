from ..wall.verify import step,legal,unique_ack,invocations
from ..selection_inventory.smoke_clock.native import natural_wait
def retail_replay(journal, calls, *, seed, session_factory, compare_frame,
                  engine_factory, inspect_before=None, map_input, watch=range(30,35), policy=None):
    if policy is None:
        engine = engine_factory()
        session = session_factory(engine)
        frame = session.reset(seed)
    else:
        frame = policy.reset(seed)
        engine = policy.env.engine
    frames, rows, first_diff, stop = {}, [], None, None
    smoke_receipt=None;intervening=[]

    def execute(action, entry):
        nonlocal frame, stop
        if policy is None:
            frame = step(session, frame, action)
            return
        try:
            frame, receipt = policy.step(frame, action)
        except (ValueError, RuntimeError) as exc:
            stop = dict(index=entry["index"], reason="policy_entry_rejected", action=action,
                        exception=type(exc).__name__, message=str(exc))
            return
        entry.setdefault("model_dispatches", []).append(receipt)

    def offered():
        return legal(policy.policy_frame(frame) if policy is not None else frame)

    for pos, row in enumerate(journal):
        i = row["index"]
        before = compare_frame(engine, frame, row["before"])
        aid, binding = map_input(row, frame, engine)
        entry = dict(index=i, command=row["command"], floor=int(frame.state.vector[3]), page=frame.page,
                     offered=offered(), retail_legal=row["legal"], public_action=aid, before=before,
                     original_before_hash=row["before"]["raw_hash"], original_after_hash=row["after"]["raw_hash"])
        rows.append(entry)
        if policy is not None:
            entry["model_before_frame"] = frame.frame_id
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
        elif aid not in offered():
            stop = dict(index=i, reason="action_missing", action=aid, binding=binding)
        else:
            execute(aid, entry)
            entry["status"] = "executed"
            for seq, raw_invocation in invocations.received(row, calls):
                if stop:
                    break
                extra, detail = invocations.binding(row, raw_invocation, frame, engine)
                if extra not in offered():
                    stop = dict(index=i, reason="additional_action_missing", action=extra, binding=detail)
                    break
                execute(extra, entry)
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
                    execute(223, entry)
                    entry['automatic_elapsed']=automatic
                    entry.setdefault('incidental_actions',[]).append(('original_elapsed_no_command',223))
                    smoke_receipt=None;intervening=[]
            if smoke_receipt and not is_smoke:intervening.append(cmd)
            if not frame.state.vector[-1]:smoke_receipt=None;intervening=[]
        if stop:
            stop.update(floor=entry["floor"], page=frame.page, offered=offered(), gaps=list(frame.action_gaps))
            entry["status"] = "stopped"
            break
        after = compare_frame(engine, frame, row["after"])
        entry["after"] = after
        if policy is not None:
            entry["model_after_frame"] = frame.frame_id
        if after and not first_diff and set(after)-{"page"}:
            first_diff = dict(index=i, phase="after", fields=after)
        if i in watch:
            frames[i] = frame
    return dict(rows=rows, completed_inputs=sum(q["status"]!="stopped" for q in rows),
                total_original_inputs=len(journal), first_substantive_difference=first_diff, stop=stop), frames


