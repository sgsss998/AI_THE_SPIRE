"""Play the restored retail event and retain physical positions and UUIDs on every decision."""
import json
import os
import selectors
import sys
import time
from pathlib import Path


def run(root):
    cfg=json.loads((root/'plan').read_bytes())
    rd=selectors.DefaultSelector()
    rd.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray()
    started=False
    rows=[]
    errors=[]
    expecting_error=False
    last={}
    next_read=0
    deadline=time.monotonic()+90
    def save(status,detail=None):
        tmp=root/'result.tmp'
        tmp.write_text(json.dumps(dict(status=status,detail=detail,rows=rows,errors=errors,last=last)))
        tmp.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>next_read:
            print('state',flush=True)
            next_read=time.monotonic()+1.3
        if not rd.select(.2):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:d=json.loads(line)
            except ValueError:continue
            if d.get('error'):
                if not expecting_error:return save('failed',d['error'])
                errors.append(dict(index=len(rows)-1,error=d['error']))
                expecting_error=False
                print('state',flush=True)
                continue
            if not d.get('ready_for_command') or expecting_error:continue
            commands=d['available_commands']
            if not d.get('in_game'):
                if not started and 'start' in commands:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True)
                    started=True
                continue
            g=d['game_state']
            if g['floor']!=cfg['floor'] or g['screen_type']!='EVENT':continue
            board=json.loads((root/'board').read_bytes()) if (root/'board').exists() else None
            opts=g.get('choice_list',[])
            last=dict(options=opts,commands=commands,board=board,
                      hp=[g['current_hp'],g['max_hp'],g['gold']],
                      deck=[[c['id'],c['upgrades'],c['uuid']] for c in g['deck']],
                      relics=[[r['id'],r['counter']] for r in g['relics']],
                      belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']])
            used=[r['label'] for r in rows]
            if 'continue' not in used:
                if opts!=['continue']:continue
            elif 'open' not in used:
                if opts!=['play']:continue
            else:
                if not board:continue
                clicks=[int(i[4:]) for i in used if i.startswith('tile')]
                cells=[j for j,face in enumerate(board['visible']) if face=='back']
                if len(cells)!=len(opts):continue
                if any(opt not in ('card'+str(cell),(board['actual'][cell] or '').lower())
                       for opt,cell in zip(opts,cells)):continue
                if len(clicks)==0:
                    if len(opts)!=12 or board['attempts']!=5:continue
                elif len(clicks)==1:
                    if len(opts)!=11 or board['attempts']!=5 or board['visible'][clicks[0]]!=board['actual'][clicks[0]]:continue
                else:
                    hit=cfg['match']
                    if board['attempts']!=4 or len(opts)!=(10 if hit else 12):continue
                    if len(last['deck'])!=len(rows[0]['deck'])+int(hit):continue
            if any(label.startswith('drop') and last['belt'][int(label[4:])][0]!='Potion Slot' for label in used):continue
            if len(rows)==len(cfg['ops']):
                rows.append(last)
                return save('settled')
            label=cfg['ops'][len(rows)]
            if label in ('continue','open'):cmd='choose 0'
            elif label.startswith('tile'):
                phys=int(label[4:])
                cmd='choose '+str(cells.index(phys))
            elif label.startswith('try'):
                cmd='potion use '+label[3:]
                expecting_error=True
            elif label.startswith('drop'):cmd='potion discard '+label[4:]
            else:return save('failed',label)
            if not expecting_error and cmd.split()[0] not in commands:return save('failed',cmd)
            rows.append(dict(last,label=label,cmd=cmd))
            save('running')
            print(cmd,flush=True)
            deadline=time.monotonic()+36
    save('failed','awaiting '+str(cfg['ops'][len(rows):]))


if __name__=='__main__':run(Path(sys.argv[1]))
