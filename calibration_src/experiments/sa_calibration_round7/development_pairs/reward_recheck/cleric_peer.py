"""Replay the old development seed to the Cleric and test the actual remove preview."""
import json
import os
from pathlib import Path
import selectors
import sys
import time
from shared import command, view


def snapshot(raw):
    game=raw['game_state']
    screen=game['screen_state']
    def cards(group):
        return [[c['uuid'],c['id'],c['upgrades']] for c in group]
    return dict(screen=game['screen_type'],event=screen.get('event_id'),gold=game['gold'],hp=game['current_hp'],
                offers=game.get('choice_list',[]),commands=raw['available_commands'], shown=cards(screen.get('cards',[])),
                selected=cards(screen.get('selected_cards',[])),deck=cards(game['deck']),
                can_cancel=screen.get('can_cancel'),confirm_up=screen.get('confirm_up'),
                belt=[[b['id'],b['can_use'],b['can_discard']] for b in game['potions']])


def run(folder):
    root=Path(folder)
    cfg=json.loads((root/'plan.json').read_bytes());jobs=cfg['jobs']
    entered=False;idx=0;phase=0;ready=selectors.DefaultSelector();ready.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();records=[];grids=[];last=None;asked=0
    def save(status):
        p=root/'state.tmp';p.write_text(json.dumps(dict(index=idx,phase=phase,status=status,commands=records,grids=grids,last=last)))
        p.replace(root/'state.json')
    def send(cmd):
        print(cmd,flush=True)
    send('ready');deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        if time.monotonic()-asked>2:
            send('state');asked=time.monotonic()
        if not ready.select(.2):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,rest=buf.partition(b'\n');buf=bytearray(rest)
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            if not entered:
                if not r.get('in_game') and 'start' in r['available_commands']:
                    send('start THE_SILENT 20 '+cfg['display']);entered=True
                continue
            if not r.get('in_game'):continue
            data=view(r);last=data;save('running')
            if idx<len(jobs):
                j=jobs[idx];v=j['prior'];a=j['aid'];ui={1:'EVENT',5:'MAP',9:'NONE',2:'COMBAT_REWARD'}[v['floor_type']]
                if (data['screen']!=ui or [data['floor'],data['hp'],data['gold']]!=[v['floor'],v['hp'],v['gold']]):continue
                if ui=='EVENT' and (v['page']=='NEOW_TALK' and data['opts']!=['talk'] or
                        v['page']=='NEOW_OFFERS' and len(data['opts'])!=4 or v['page']=='NEOW_RESULT' and data['opts']!=['leave'] or
                        idx==len(jobs)-1 and data['event']!='The Cleric'):continue
                if ui=='NONE' and (data['en']!=v['energy'] or [c[0] for c in data['hand']]!=v['hand'] or
                    [c[1] for c in data['enemies']]!=[z[1] for z in v['enemies']]):continue
                if ui=='MAP' and not data['opts']:continue
                cmd=command(a,ui)
                if cmd.split()[0] not in data['cmds']:continue
                records.append(dict(index=idx,command=cmd,prior=data));idx+=1
            else:
                spot=snapshot(r);screen=spot['screen'];available=spot['commands']
                if phase==0:
                    if screen!='GRID' or len(spot['shown'])!=12 or spot['selected'] or spot['gold']!=137:continue
                    cmd='choose 1'
                elif phase==1:
                    if screen!='GRID' or spot['selected'] not in ([],[grids[0]['shown'][1]]) or 'confirm' not in available:continue
                    cmd='key CANCEL' if 'cancel' in available else 'confirm'
                elif phase==2 and grids[1]['sent']=='key CANCEL':
                    if screen!='GRID' or spot['selected'] or spot['shown']!=grids[0]['shown']:continue
                    cmd='choose 2'
                elif phase==3 and grids[1]['sent']=='key CANCEL':
                    if screen!='GRID' or spot['selected'] not in ([],[grids[0]['shown'][2]]) or 'confirm' not in available:continue
                    cmd='confirm'
                elif screen=='EVENT' and spot['event']=='The Cleric' and spot['offers']==['leave'] and len(spot['deck'])==12:
                    cmd='choose 0'
                elif screen=='MAP' and grids[-1]['screen']=='EVENT' and spot['offers']:
                    grids.append(spot);save('settled');return
                else:continue
                if cmd.split()[0] not in available:continue
                spot['sent']=cmd;grids.append(spot);phase+=1
            time.sleep(.25);send(cmd);deadline=time.monotonic()+36;save('running')
    save('unmatched')


if __name__=='__main__':
    run(sys.argv[1])
