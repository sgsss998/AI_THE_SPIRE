import json,sys,os,time,selectors
from pathlib import Path
CONFIG=None
def main(root):
    root=Path(root);reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    b=bytearray();rows=[];started=False;poll=0;until=time.monotonic()+100
    def save(status,last=None):
        p=root/'status.tmp';p.write_text(json.dumps(dict(status=status,last=last,rows=rows)));p.replace(root/'state')
    print('ready',flush=True)
    while time.monotonic()<until:
        if time.monotonic()-poll>1:print('state',flush=True);poll=time.monotonic()
        if not reader.select(.12):continue
        b.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in b:
            line,_,remaining=b.partition(b'\n');b=bytearray(remaining)
            try:msg=json.loads(line)
            except ValueError:continue
            cs=msg.get('available_commands',[])
            if not msg.get('ready_for_command'):continue
            if not started:
                if 'start' in cs:print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True);started=True
                continue
            if not msg.get('in_game'):continue
            g=msg['game_state'];s=g['screen_type'];c=g.get('combat_state') or {};p=g['potions']
            if g['floor']!=1:continue
            n=len(rows);slot=CONFIG['slot'];view=g['screen_state'];faces=CONFIG['names']
            last=dict(i=n,screen=s,discard=[x['id'] for x in c.get('discard_pile',[])],cards=[x['id'] for x in view.get('cards',[])])
            save('running',last)
            if n==0:
                if 'potion' not in cs or len(last['discard'])!=len(faces) or p[1-slot]['id']!='LiquidMemories':continue
                cmd=f'potion use {1-slot}'
            elif n==1:
                if s!='GRID' or 'choose' not in cs:continue
                cmd=('potion use ' if p[slot]['can_use'] else 'potion discard ')+str(slot)
            elif n==2:
                if s!='GRID' or p[slot]['id']!='Potion Slot':continue
                cmd='choose '+str(CONFIG['position'])
            else:
                if s=='GRID' or s=='NONE' and 'end' not in cs:continue
                if s not in ('HAND_SELECT','NONE','COMBAT_REWARD'):continue
                rows.append(dict(snapshot=msg,command=None));save('settled');return
            rows.append(dict(snapshot=msg,command=cmd));save('running',last);print(cmd,flush=True);until=time.monotonic()+32
    save('unmatched')
if __name__=='__main__':main(sys.argv[1])
