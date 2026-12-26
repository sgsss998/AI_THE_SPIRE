            g=q['game_state'];ui=g['screen_type'];ss=g['screen_state'];battle=g.get('combat_state') or {}
            if before is None:
                if signature(q)!=signature(history[-1]['after']['raw']):continue
                before=q
            if pending:
                kind,wanted,at=pending;ids=[x['uuid'] for x in ss.get('selected',[])]
                if kind=='confirm' and ui=='NONE' and any(p['id']=='Night Terror' for p in battle.get('player',{}).get('powers',[])):
                    return save('settled',q)
                if kind=='confirm' or ui!='HAND_SELECT' or ids!=wanted or time.monotonic()-at<.16:continue
                pending=None
            if ui!='HAND_SELECT':continue
            ops=plan['ops']
            if len(steps)==len(ops):
                cmd='key CONFIRM';kind='confirm';ids=[]
            else:
                op=ops[len(steps)]
                if op=='undo':
                    if len(ss['selected'])!=1:continue
                    # Allow the selected card to settle at the original bridge coordinates.
                    time.sleep(.65);cmd='click left 960 380 1';ids=[];kind='undo'
                else:
                    idx=int(op);ids=[ss['hand'][idx]['uuid']];cmd=f'key CARD_{idx+1}';kind='select'
            pending=(kind,ids,time.monotonic());steps.append(dict(raw=q,command=cmd))
            print(cmd,flush=True);deadline=time.monotonic()+38;continue
