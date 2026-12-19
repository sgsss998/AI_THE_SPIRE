"""Drive the retained real hand screen and capture both rejected and accepted inputs."""
import json
import os
from pathlib import Path
import selectors
import sys
import time


def run(root):
    cfg=json.loads((root/'plan').read_bytes())
    stream=selectors.DefaultSelector()
    stream.register(sys.stdin,selectors.EVENT_READ)
    rows=[]
    errors=[]
    pending_error=False
    previous=None
    buf=b''
    started=False
    poll=0
    last={}
    def save(status):
        tmp=root/'result.new'
        tmp.write_text(json.dumps(dict(status=status,rows=rows,errors=errors,last=last)))
        tmp.replace(root/'result')
    print('ready',flush=True)
    deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        if time.monotonic()-poll>.4:
            print('state',flush=True)
            poll=time.monotonic()
        if not stream.select(.15):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:msg=json.loads(line)
            except ValueError:continue
            if msg.get('error'):
                errors.append(dict(at=len(rows)-1,error=msg['error']))
                if not pending_error:
                    save('unexpected_rejection')
                    return
                pending_error=False
                previous=None
                print('state',flush=True)
                continue
            if pending_error or not msg.get('ready_for_command'):continue
            rights=msg.get('available_commands',[])
            if not msg.get('in_game'):
                if not started and 'start' in rights:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True)
                    started=True
                continue
            g=msg['game_state']
            ui=g['screen_type']
            wp=root/'witness'
            if g['floor']!=cfg['floor'] or not wp.exists():continue
            w=json.loads(wp.read_bytes())
            pots=g['potions']
            if w['ui']!=ui or w['belt']!=[p['id'] for p in pots] or w==previous:continue
            if ui=='HAND_SELECT' and any([r['uuid'] for r in g['screen_state'].get(k,[])]!=[r[0] for r in w[k]] for k in ('hand','selected')):continue
            if not rows and ([r[1] for r in w['hand']] != [r[0] for r in cfg['piles'][0]] or w['hp']!=int(cfg['stats'][0])):continue
            last=dict(screen=ui,witness=w,rights=rights,inventory=[[p['id'],p['can_use'],p['can_discard'],p.get('requires_target')] for p in pots], menu=g['screen_state'])
            cmd=cfg['commands'][len(rows)]
            mode=cmd.split()[0]
            if mode=='stop':
                if ui!='NONE' or 'end' not in rights:continue
            elif mode=='reward':
                if ui!='COMBAT_REWARD':continue
            elif mode=='play':
                if ui!='NONE' or 'play' not in rights:continue
            elif ui!='HAND_SELECT' or (mode=='reject' and 'potion' not in rights) or (mode not in ('replace','undo','reject') and mode not in rights):continue
            rows.append(dict(last,command=cmd))
            previous=w
            deadline=time.monotonic()+30
            if mode in ('stop','reward'):
                save('settled')
                return
            save('running')
            if mode in ('undo','replace'):
                tmp=root/'click.tmp';tmp.write_text(cmd);tmp.replace(root/'pick')
            else:
                if mode=='reject':
                    cmd=cmd.removeprefix('reject ')
                    pending_error=True
                print(cmd,flush=True)
    save('timed_out')


if __name__=='__main__':run(Path(sys.argv[1]))
