"""Send original CommMod tile indices, observing the game's independent physical board and permanent pickup."""
from pathlib import Path
import json,os,selectors,sys,time
def run(folder):
    root=Path(folder);cfg=json.loads((root/'inputs').read_text());i=-1;rows=[];last=None;asked=0;deadline=time.monotonic()+80;target=None
    def save(status):
        p=root/'state.tmp';p.write_text(json.dumps(dict(status=status,index=i,rows=rows,last=last)));p.replace(root/'state')
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1:print('state',flush=True);asked=time.monotonic()
        if not rd.select(.12):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,rest=buf.partition(b'\n');buf=bytearray(rest)
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            cmds=r['available_commands']
            if i<0:
                if not r.get('in_game') and 'start' in cmds:print('start THE_SILENT 20 '+cfg['display'],flush=True);i=0
                continue
            if not r.get('in_game'):continue
            g=r['game_state'];opts=g.get('choice_list',[]);sc=g['screen_type'];board=None
            if (root/'board').exists():board=json.loads((root/'board').read_bytes())
            last=dict(floor=g['floor'],hp=g['current_hp'],gold=g['gold'],choices=opts,cmds=cmds,screen=sc,board=board,
                potions=[x['id'] for x in g['potions']],relics=[x['id'] for x in g['relics']],deck=[[x['id'],x['uuid']] for x in g['deck']])
            save('running');cmd=None
            if i in (0,1):
                if opts!=[['continue'],['play']][i]:continue
                cmd='choose 0'
            elif i==2:
                if not board or len(opts)!=12 or 'potion' not in cmds or board['visible']!=['back']*12:continue
                cmd='potion discard 0'
            elif i in (3,4):
                if not board or 'choose' not in cmds or last['potions'][0]!='Potion Slot':continue
                if target is None:
                    target=next((n,j) for n in range(12) for j in range(n+1,12) if board['actual'][n]==board['actual'][j])
                visible=board['visible'];chosen=target[i-3];legal=[j for j,x in enumerate(visible) if x=='back']
                if len(legal)!=len(opts) or any(opts[k]!='card'+str(j) for k,j in enumerate(legal)):continue
                if i==4 and visible[target[0]]!=board['actual'][target[0]]:continue
                cmd='choose '+str(legal.index(chosen));last['physical_target']=chosen
            elif i==5 and board and board['attempts']==4 and len(last['deck'])==len(rows[0]['deck'])+1 and len(opts)==10:
                rows.append(last);save('settled');return
            if cmd:
                last['sent']=cmd;rows.append(last);time.sleep(.24);print(cmd,flush=True);i+=1;deadline=time.monotonic()+35
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
