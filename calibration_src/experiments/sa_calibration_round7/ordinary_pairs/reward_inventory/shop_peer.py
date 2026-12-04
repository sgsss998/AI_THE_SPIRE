"""Enter the actual old-seed shop, buy the original Cauldron, drink a gift and return to the merchant."""
from pathlib import Path
import json,os,sys,selectors,time
from shared import view, command


def snapshot(r):
    g=r['game_state'];s=g['screen_state']
    return dict(screen=g['screen_type'],floor=g['floor'],hp=g['current_hp'],max=g['max_hp'],gold=g['gold'],
                opts=g.get('choice_list',[]),items=s.get('rewards',[]),cmds=r['available_commands'],
                relics=[[k['id'],k['counter']] for k in g['relics']],belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']])


def run(folder):
    root=Path(folder);cfg=json.loads((root/'plan.json').read_text());jobs=cfg['jobs'];idx=-1;trail=[];seen=[];last=None;wait=time.monotonic()+70;asked=0
    def send(cmd):print(cmd,flush=True)
    def save(status):
        tmp=root/'state.tmp';tmp.write_text(json.dumps(dict(status=status,index=idx,trail=trail,receipts=seen,last=last)));tmp.replace(root/'state.json')
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();send('ready')
    while time.monotonic()<wait:
        if time.monotonic()-asked>3:send('state');asked=time.monotonic()
        if not rd.select(.2):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,rem=buf.partition(b'\n');buf=bytearray(rem)
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            if idx==-1:
                if not r.get('in_game') and 'start' in r['available_commands']:send('start THE_SILENT 20 '+cfg['display']);idx=0
                continue
            if not r.get('in_game'):continue
            data=view(r);snap=snapshot(r);last=[data,snap];ui=data['screen'];opt=data['opts'];cmds=data['cmds']
            if idx<len(jobs):
                j=jobs[idx];v=j['prior'];a=j['aid']
                if [data['floor'],data['hp'],data['gold']]!=[v['floor'],v['hp'],v['gold']]:continue
                if v['layout']:expected='HAND_SELECT'
                elif v['page']=='CARD_REWARD':expected='CARD_REWARD'
                else:expected={1:'EVENT',2:'COMBAT_REWARD',5:'MAP',8:'SHOP_SCREEN',9:'NONE',11:'SHOP_ROOM'}.get(v['floor_type'])
                if v['page']=='SHOP_ROOM':expected='SHOP_ROOM'
                if ui!=expected:continue
                if ui=='NONE' and ([z[0] for z in data['hand']]!=v['hand'] or data['en']!=v['energy'] or [m[1] for m in data['enemies']]!=[m[1] for m in v['enemies']]):continue
                if ui=='EVENT' and (v['page']=='NEOW_TALK' and opt!=['talk'] or v['page']=='NEOW_OFFERS' and len(opt)!=4 or v['page']=='NEOW_RESULT' and opt!=['leave']):continue
                if ui=='MAP' and not opt or ui=='COMBAT_REWARD' and len(opt)!=sum(x[0] in (3,4,15) for x in v['offers']):continue
                if ui=='HAND_SELECT' and len(data['selected'])!=len(v['layout']['selected']):continue
                cmd=command(a,ui)
                if ui=='SHOP_SCREEN':
                    if not any('cauldron' in option.lower() for option in opt):continue
                    cmd='choose '+str(next(i for i,option in enumerate(opt) if 'cauldron' in option.lower()))
                if ui=='SHOP_ROOM' and not opt:continue
                if idx>=28:seen.append(dict(**snap,sent=cmd))
            else:
                phase=idx-len(jobs);ids=[row[0] for row in snap['belt']]
                if phase==0:
                    if ui!='COMBAT_REWARD' or ids!=['SmokeBomb','Fruit Juice'] or len(opt)!=3:continue
                    cmd='potion use 1'
                elif phase==1:
                    if ui!='COMBAT_REWARD' or ids!=['SmokeBomb','Potion Slot'] or snap['max']!=seen[-1]['max']+5 or len(opt)!=3:continue
                    cmd='potion discard 0'
                elif phase==2:
                    if ui!='COMBAT_REWARD' or ids!=['Potion Slot','Potion Slot'] or len(opt)!=3:continue
                    cmd='proceed'
                elif phase==3:
                    if ui!='MAP' or not opt or 'return' not in cmds:continue
                    cmd='return'
                elif phase==4:
                    if ui=='MAP':continue
                    if ui=='COMBAT_REWARD' and opt:cmd='choose 0'
                    elif ui=='SHOP_ROOM' and opt:cmd='choose 0'
                    elif ui=='SHOP_SCREEN':
                        seen.append(snap);save('settled');return
                    else:
                        seen.append(snap);save('returned_other');return
                else:
                    if ui=='COMBAT_REWARD' and ids==['Potion Slot','Potion Slot'] or ui=='SHOP_ROOM':continue
                    seen.append(snap);save('settled');return
                seen.append(dict(**snap,sent=cmd))
            if cmd.split()[0] not in cmds:save('unavailable');return
            trail.append(dict(index=idx,screen=ui,command=cmd));idx+=1;time.sleep(.24);send(cmd);save('running');wait=time.monotonic()+26
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
