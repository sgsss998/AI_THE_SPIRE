import json
import os
from pathlib import Path
import selectors
import sys
import time


SOZU=False

def main(folder):
    folder=Path(folder)
    poll=selectors.DefaultSelector();poll.register(sys.stdin,selectors.EVENT_READ)
    pending=bytearray();rows=[];started=False;ask=0;last={}
    def save(status):
        path=folder/'state.tmp';path.write_text(json.dumps(dict(status=status,rows=rows,last=last)));path.replace(folder/'state')
    print('ready',flush=True)
    deadline=time.monotonic()+105
    while time.monotonic()<deadline:
        if time.monotonic()-ask>1:
            print('state',flush=True);ask=time.monotonic()
        if not poll.select(.13):continue
        pending.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in pending:
            line,_,tail=pending.partition(b'\n');pending=bytearray(tail)
            try:q=json.loads(line)
            except ValueError:continue
            commands=q.get('available_commands',[])
            if not q.get('ready_for_command'):continue
            if not started:
                if 'start' in commands:
                    print('start THE_SILENT 20 '+(folder/'seed').read_text(),flush=True);started=True
                continue
            if not q.get('in_game'):continue
            g=q['game_state'];page=g['screen_type'];state=g.get('screen_state',{});offers=state.get('rewards',[])
            if g['floor']!=20:continue
            last=dict(page=page,choices=g.get('choice_list'),commands=commands,offers=offers)
            save('running')
            n=len(rows);cmd=None
            if n==0 and page=='EVENT' and len(g.get('choice_list',[]))==2:cmd='choose 1'
            elif n==1 and 'play' in commands:
                combat=g['combat_state']
                if [c['id'] for c in combat['hand']]==['Dagger Spray'] and all(m['current_hp']==1 for m in combat['monsters']):cmd='play 1'
            elif SOZU and n==3 and page=='COMBAT_REWARD' and 'proceed' in commands and 'POTION' not in [r['reward_type'] for r in offers]:cmd='proceed'
            elif SOZU and n==4 and page=='MAP':
                rows.append(dict(snapshot=q,command=None));save('settled');return
            elif n>=2 and page=='COMBAT_REWARD' and 'choose' in commands:
                types=[r['reward_type'] for r in offers]
                desired=('POTION' if n==2 else None) if SOZU else {2:'RELIC',3:'GOLD',4:'CARD'}.get(n)
                if desired in types:cmd='choose '+str(types.index(desired))
            elif n==5 and page=='CARD_REWARD' and 'choose' in commands:cmd='choose 1'
            elif n==6 and (page in ('COMBAT_REWARD','MAP') or g['room_phase']=='COMPLETE'):
                rows.append(dict(snapshot=q,command=None));save('settled');return
            if cmd:
                rows.append(dict(snapshot=q,command=cmd));save('running');print(cmd,flush=True);deadline=time.monotonic()+34
    save('unmatched')


if __name__=='__main__':main(sys.argv[1])
