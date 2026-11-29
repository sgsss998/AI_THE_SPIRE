"""Drive the real game through CommunicationMod and retain matching original object snapshots."""
import os,sys,json,time,selectors
from pathlib import Path

def run(root):
    cfg=json.loads((root/'plan').read_text());rows=[];last=None;old=None;started=False;poll=0;buf=bytearray();awaiting_error=False;errors=[]
    stream=selectors.DefaultSelector();stream.register(sys.stdin,selectors.EVENT_READ)
    def save(status):
        f=root/'result.tmp';f.write_text(json.dumps(dict(status=status,rows=rows,last=last,errors=errors)));f.replace(root/'result')
    print('ready',flush=True)
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        if time.monotonic()-poll>.5:print('state',flush=True);poll=time.monotonic()
        if not stream.select(.1):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:msg=json.loads(line)
            except ValueError:continue
            if msg.get('error'):
                if not awaiting_error:
                    errors.append(dict(at=len(rows)-1,error=msg['error']));save('failed');return
                errors.append(dict(at=len(rows)-1,error=msg['error']));awaiting_error=False;old=None;print('state',flush=True);continue
            if awaiting_error:continue
            cmds=msg.get('available_commands',[])
            if not msg.get('ready_for_command'):continue
            if not msg.get('in_game'):
                if not started and 'start' in cmds:print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            g=msg['game_state'];ui=g['screen_type'];wpath=root/'witness'
            if not wpath.is_file():continue
            w=json.loads(wpath.read_bytes());pots=g['potions']
            if w['ui']!=ui or w['belt']!=[p['id'] for p in pots] or w==old:continue
            if ui=='HAND_SELECT' and any([x['uuid'] for x in g['screen_state'].get(k,[])]!=[x[0] for x in w[k]] for k in ('selected','hand')):continue
            last=dict(object_state=w,available=cmds,belt=[[p['id'],p['can_use'],p['can_discard'],p.get('requires_target')] for p in pots])
            cmd=cfg['script'][len(rows)];op=cmd.split()[0]
            if not rows and cfg['task']=='RETAIN' and not (root/'attack').exists():continue
            if not rows and ([r[1] for r in w['hand']]!=[r[0] for r in cfg['position']['slots']] or ui!='NONE'):continue
            if not rows and [x[3] for x in w['exhaust']]!=[x[1] for x in cfg['position'].get('exhaust',[])]:continue
            if cmd=='stop':
                if ui!='NONE' or 'end' not in cmds:continue
                rows.append(last);save('settled');return
            if op=='reject':
                attempted=cmd.removeprefix('reject ')
                if ui!='HAND_SELECT' or 'potion' not in cmds:continue
                rows.append(dict(last,rejected=attempted));old=w;awaiting_error=True;save('running');print(attempted,flush=True);continue
            if op not in cmds or (len(rows)>0 and ui!='HAND_SELECT'):continue
            if op=='potion' and not pots[int(cmd.split()[2])]['can_use' if 'use' in cmd else 'can_discard']:continue
            rows.append(dict(last,command=cmd));old=w;save('running');print(cmd,flush=True)
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
