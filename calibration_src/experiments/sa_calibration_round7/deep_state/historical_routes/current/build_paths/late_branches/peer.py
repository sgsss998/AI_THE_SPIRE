"""Record a native Nightmare and Fairy discard after both Cultists are dead and the boss has revived."""
import json,os,selectors,sys,time
from pathlib import Path

def run(folder):
    root=Path(folder)
    reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];started=False;asked=0;deadline=time.monotonic()+100;last=None
    def save(status):
        tmp=root/'state.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last)));tmp.replace(root/'state')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.2:
            print('state',flush=True);asked=time.monotonic()
        if not reader.select(.16):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,tail=buf.partition(b'\n');buf=bytearray(tail)
            try:s=json.loads(line)
            except ValueError:continue
            if not s.get('ready_for_command'):continue
            commands=s['available_commands']
            if not started:
                if 'start' in commands:print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True);started=True
                continue
            if not s.get('in_game'):continue
            g=s['game_state'];c=g.get('combat_state',{});m=c.get('monsters',[])
            if g.get('floor')!=50 or len(m)!=3:continue
            screen=g['screen_type'];view=g['screen_state'];belt=g['potions'][0];i=len(rows)
            last=dict(screen=screen,hp=[(x['id'],x['current_hp'],x['half_dead'],x['is_gone']) for x in m],energy=c['player']['energy'],
                      index=i,commands=commands,hand=[x['id'] for x in c['hand']],selection=[x['id'] for x in view.get('selected',[])])
            save('running')
            if i<3:
                if screen!='NONE' or 'end' not in commands:continue
                if any(not x['is_gone'] for x in m[:i]):continue
                options=[j+1 for j,k in enumerate(c['hand']) if k['id']=='RitualDagger' and k['is_playable']]
                if not options:continue
                cmd=f'play {options[0]} {i}'
            elif i==3:
                if screen!='NONE' or not m[2]['half_dead'] or 'end' not in commands:continue
                cmd='end'
            elif i==4:
                if screen!='NONE' or m[2]['half_dead'] or m[2]['current_hp']!=320 or 'end' not in commands:continue
                viable=[j+1 for j,k in enumerate(c['hand']) if k['id']=='Night Terror' and k['is_playable']]
                if not viable:continue
                cmd='play '+str(viable[0])
            elif i==5:
                if screen!='HAND_SELECT' or view['selected'] or 'choose' not in commands:continue
                targets=[j for j,card in enumerate(view['hand']) if card['id']=='RitualDagger']
                if not targets:continue
                cmd='choose '+str(targets[-1])
            elif i==6:
                if screen!='HAND_SELECT' or len(view['selected'])!=1 or not belt['can_discard'] or belt['can_use']:continue
                cmd='potion discard 0'
            elif i==7:
                if screen!='HAND_SELECT' or len(view['selected'])!=1 or belt['id']!='Potion Slot':continue
                cmd='key CONFIRM'
            elif i==8:
                if screen!='NONE' or 'end' not in commands or rows[6]['snapshot']['game_state']['screen_state']['selected'][0]['uuid'] not in [k['uuid'] for k in c['hand']]:continue
                cmd='end'
            else:
                if screen!='NONE' or 'end' not in commands or c['turn']<=rows[8]['snapshot']['game_state']['combat_state']['turn']:continue
                rows.append(dict(command=None,snapshot=s));save('settled');return
            rows.append(dict(command=cmd,snapshot=s));save('running');print(cmd,flush=True);deadline=time.monotonic()+35
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
