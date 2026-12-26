"""Collect Panache's visible countdown and the damage on every played Deflect."""
import json
import os
import selectors
import sys
import time
from pathlib import Path

def run(folder):
    root=Path(folder)
    reader=selectors.DefaultSelector()
    reader.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray()
    rows=[]
    deadline=time.monotonic()+100
    asked=0
    started=False
    last=None
    def save(status):
        tmp=root/'state.tmp'
        tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last)))
        tmp.replace(root/'state')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.2:
            print('state',flush=True);asked=time.monotonic()
        if not reader.select(.16):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,tail=buf.partition(b'\n')
            buf=bytearray(tail)
            try:s=json.loads(line)
            except ValueError:continue
            if not s.get('ready_for_command'):continue
            if not started:
                if 'start' in s['available_commands']:
                    print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True);started=True
                continue
            if not s.get('in_game'):continue
            g=s['game_state'];c=g.get('combat_state',{})
            if g['floor']!=44 or len(c.get('monsters',[]))!=3 or 'end' not in s['available_commands']:continue
            hand=c['hand']
            powers=c['player']['powers']
            countdown=next((power['amount'] for power in powers if power['id']=='Panache'),0)
            last=dict(index=len(rows),count=countdown,hand=[x['id'] for x in hand],turn=c['turn'])
            save('running')
            required=(0,5,4,3,2,1,5)
            i=len(rows)
            if len(hand)!=7-i or countdown!=required[i]:continue
            if i==6:
                rows.append(dict(command=None,snapshot=s));save('settled');return
            name='Panache' if i==0 else 'Deflect'
            index=next(j+1 for j,card in enumerate(hand) if card['id']==name and card['is_playable'])
            cmd='play '+str(index)
            rows.append(dict(command=cmd,snapshot=s));save('running');print(cmd,flush=True)
            deadline=time.monotonic()+35
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
