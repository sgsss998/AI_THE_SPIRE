"""Play the archived opening, then take real potion actions while an original reward remains open."""
import json, os, selectors, sys, time
from pathlib import Path
from shared import compact


def run(folder):
    root = Path(folder)
    cfg = json.loads((root/'jobs.json').read_text())
    jobs, mode = cfg['jobs'], cfg['mode']
    rd = selectors.DefaultSelector()
    rd.register(sys.stdin, selectors.EVENT_READ)
    buf=bytearray(); idx=-1; receipts=[]; prefix=[]; last=None
    def send(cmd): print(cmd,flush=True)
    def save(status):
        t=root/'state.tmp';t.write_text(json.dumps(dict(status=status,index=idx,prefix=prefix,witnesses=receipts,last=last)))
        t.replace(root/'state.json')
    def read(raw):
        g=raw['game_state'];sc=g['screen_state']
        return dict(screen=g['screen_type'],floor=g['floor'],hp=g['current_hp'],max=g['max_hp'],gold=g['gold'],
                    options=g.get('choice_list',[]),rows=sc.get('rewards'),cards=[[c['id'],c['upgrades'],c['uuid']] for c in sc.get('cards',[])],
                    belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']],commands=raw['available_commands'])
    send('ready'); deadline=time.monotonic()+70; queried=0
    while time.monotonic()<deadline:
        if time.monotonic()-queried>3:send('state');queried=time.monotonic()
        if not rd.select(.2):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,rem=buf.partition(b'\n');buf=bytearray(rem)
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            if idx==-1:
                if not r.get('in_game') and 'start' in r['available_commands']:send('start THE_SILENT 20 F');idx=0
                continue
            if not r.get('in_game'):continue
            g=r['game_state'];last=read(r);scr=last['screen'];ids=[p[0] for p in last['belt']]; n=len(receipts)
            if idx<len(jobs):
                j=jobs[idx]
                if compact(r)!=j['before']:continue
                a=j['aid'];cmd=j['command']
                if scr=='HAND_SELECT':
                    if 110<=a<120:cmd='key CARD_'+str(a-109)
                    if a==172:cmd='key CONFIRM'
                prefix.append(dict(index=idx,command=cmd,floor=g['floor']))
            else:
                if last['floor']!=1:continue
                want_screen='COMBAT_REWARD'
                if mode=='brew-card' and n>0:want_screen='CARD_REWARD'
                if scr!=want_screen:continue
                if n==0:
                    if (mode.startswith('brew') and ids!=['EntropicBrew','Potion Slot'] or mode=='fairy' and ids!=['FairyPotion','Explosive Potion'] or mode=='juice' and ids!=['SmokeBomb','Fruit Juice']):continue
                    if last['options']!=['gold','card']:continue
                    cmd={'brew-card':'choose 1','brew-reward':'potion use 0','fairy':'potion discard 0','juice':'potion use 1'}[mode]
                elif mode=='brew-card' and n==1:
                    if len(last['cards'])!=3 or ids[0]!='EntropicBrew':continue
                    cmd='potion use 0'
                elif mode.startswith('brew') and n==(2 if mode=='brew-card' else 1):
                    if 'Potion Slot' in ids:continue
                    cmd='potion discard 0'
                else:
                    if mode.startswith('brew') and ids[0]!='Potion Slot' or mode=='fairy' and ids!=['Potion Slot','Explosive Potion'] or mode=='juice' and ids!=['SmokeBomb','Potion Slot']:continue
                    receipts.append(last);save('settled');return
                receipts.append(dict(**last,sent=cmd))
            if cmd.split()[0] not in r['available_commands']:save('command_unavailable');return
            idx+=1;time.sleep(.22);send(cmd);save('running');deadline=time.monotonic()+32
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
