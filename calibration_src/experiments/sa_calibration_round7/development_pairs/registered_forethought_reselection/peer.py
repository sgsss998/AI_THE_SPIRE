"""Drive the retail hand with physical keyboard/mouse input and observe settled card object IDs and the real pile order."""
import json,os,selectors,sys,time
from pathlib import Path
def run(root):
    plan=json.loads((root/'plan').read_bytes());ops=plan['ops'];stream=selectors.DefaultSelector();stream.register(sys.stdin,selectors.EVENT_READ)
    rows=[];pending=None;latest={};started=False;asked=0;buffer=b'';deadline=time.monotonic()+100
    def save(status):
        p=root/'result.tmp';p.write_text(json.dumps(dict(status=status,rows=rows,last=latest)));p.replace(root/'result')
    def fingerprint(w):return tuple(tuple(x[0] for x in w[k]) for k in ('hand','selected','draw','discard','exhaust'))
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>asked:
            print('state',flush=True);asked=time.monotonic()+.2
            if pending is not None and (root/'witness').exists():
                seen=json.loads((root/'witness').read_bytes());latest['physical']={k:seen.get(k) for k in ('ui','tick','hit','hand','selected')}
                if pending[2]=='undo' and seen['ui'] not in ('NONE','HAND_SELECT') and seen['tick']-pending[0]>=30:
                    rows[-1]['interrupted_by']=seen['ui'];rows.append(dict(ui=seen['ui'],original_commands=latest.get('commands'),witness=seen));return save('settled')
                save('running')
        if not stream.select(.08):continue
        v=os.read(sys.stdin.fileno(),65536)
        if not v:break
        buffer+=v
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):rows.append(dict(error=q['error']));return save('error')
            if 'game_state' in q:latest['wire_ui']=q['game_state'].get('screen_type');latest['commands']=q.get('available_commands',[])
            if not q.get('ready_for_command'):continue
            cmds=q['available_commands']
            if not q.get('in_game'):
                if not started and 'start' in cmds:started=True;print('start THE_SILENT 20 '+plan['display'],flush=True)
                continue
            g=q['game_state'];ui=g['screen_type'];c=g.get('combat_state',{});ss=g['screen_state']
            if g['floor']!=14 or ui not in ('NONE','HAND_SELECT') or not (root/'witness').exists():continue
            snap={'raw':{'available_commands':cmds,'game_state':{k:g[k] for k in ('screen_type','screen_state','current_hp','max_hp','gold','floor','act','potions')}}}
            snap['raw']['game_state']['combat_state']={'turn':c['turn'],'hand':c['hand'],'card_in_play':c.get('card_in_play')}
            w=json.loads((root/'witness').read_bytes())
            if w['ui']!=ui or [x[0] for x in w['hand']]!=[v['uuid'] for v in c.get('hand',[])]:continue
            if ui=='HAND_SELECT' and [x[0] for x in w['selected']]!=[v['uuid'] for v in ss.get('selected',[])]:continue
            if pending:
                start,signature,op=pending
                minimum=60 if len(rows)<len(ops) and ops[len(rows)]=='mouse' else 12
                if w['tick']-start<minimum:continue
                changed=fingerprint(w)!=signature
                if not changed and w['tick']-start<100:continue
                # An unchanged key is evidence only after the original has advanced at least 100 update frames.
                if op=='play' and not (ui=='HAND_SELECT' and len(w['hand'])==6):continue
                if op=='confirm' and ui!='NONE':continue
                rows[-1]['changed']=changed;rows[-1]['elapsed_original_updates']=w['tick']-start
            if len(rows)==len(ops):
                rows.append(dict(ui=ui,original_commands=cmds,witness=w,snap=snap));return save('settled')
            op=ops[len(rows)]
            if op=='play':
                if ui!='NONE' or len(w['hand'])!=7 or 'play' not in cmds:continue
                cmd='play 5'
            elif ui!='HAND_SELECT':return save('lost-hand-select')
            elif op=='confirm':
                if len(w['selected'])!=1 or 'confirm' not in cmds:return save('cannot-confirm')
                cmd='key CONFIRM'
            elif op=='undo':cmd='key CANCEL'
            elif op=='early':cmd='key CONFIRM'
            elif op=='mouse':
                if 'hit' not in w:return save('no-selected-hitbox')
                x,y=w['hit'];cmd=f'click left {x} {y} 1'
            else:
                rank=int(op.removeprefix('rank'));cmd=f'key CARD_{rank+1}'
            rows.append(dict(op=op,command=cmd,ui=ui,original_commands=cmds,witness=w,snap=snap));pending=(w['tick'],fingerprint(w),op)
            save('running');print(cmd,flush=True);deadline=time.monotonic()+39
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
