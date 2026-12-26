"""Read the same original inputs up to the treasure, then use the real physical bottle once."""
import json,os,sys,time,selectors
from pathlib import Path
from shared import compact

def run(folder):
    root=Path(folder);plan=json.loads((root/'plan.json').read_text());jobs=plan['jobs'];slot=-1;receipts=[];trail=[];last=None;asked=0;wait=time.monotonic()+75
    def save(status):
        p=root/'record.tmp';p.write_text(json.dumps(dict(status=status,index=slot,last=last,trail=trail,receipts=receipts)));p.replace(root/'record.json')
    def send(command):print(command,flush=True)
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();send('ready')
    while time.monotonic()<wait:
        if time.monotonic()-asked>2:send('state');asked=time.monotonic()
        if not rd.select(.2):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,remaining=buf.partition(b'\n');buf=bytearray(remaining)
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            if slot<0:
                if not r.get('in_game') and 'start' in r['available_commands']:send('start THE_SILENT 20 '+plan['display']);slot=0
                continue
            if not r.get('in_game'):continue
            cur=compact(r);g=r['game_state'];last=cur
            if slot<len(jobs):
                j=jobs[slot]
                expected=j['before']
                if cur['screen']=='HAND_SELECT':
                    if any(cur[k]!=value for k,value in expected.items() if k!='choices'):continue
                elif cur!=expected:continue
                cmd=j['command']
            else:
                if cur['floor']!=9 or cur['screen']!='COMBAT_REWARD':continue
                rows=g['screen_state']['rewards'];belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']]
                snap=dict(choices=cur['choices'],hp=g['current_hp'],max=g['max_hp'],gold=g['gold'],belt=belt,rewards=rows,
                          relics=[[k['id'],k['counter']] for k in g['relics']],commands=r['available_commands'])
                if not receipts:
                    if belt[0]!=['EntropicBrew',True,True] or len(rows)!=(2 if plan['before_mango'] else 0):continue
                    cmd='potion use 0'
                elif len(receipts)==1:
                    if 'Potion Slot' in cur['belt']:continue
                    if rows!=receipts[0]['rewards']:continue
                    cmd='choose 0' if plan['before_mango'] else 'potion discard 0'
                else:
                    if plan['before_mango'] and (rows or not any(x['id']=='Mango' for x in g['relics'])):continue
                    if not plan['before_mango'] and cur['belt'][0]!='Potion Slot':continue
                    receipts.append(snap);save('settled');return
                receipts.append(dict(**snap,sent=cmd))
            if cmd.split()[0] not in r['available_commands']:save('command_unavailable');return
            trail.append([slot,cur['screen'],cmd]);slot+=1;time.sleep(.23);send(cmd);wait=time.monotonic()+38;save('running')
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
