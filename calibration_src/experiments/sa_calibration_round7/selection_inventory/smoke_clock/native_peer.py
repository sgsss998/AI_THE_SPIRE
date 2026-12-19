"""Replay the archived seed fifteen and try the original potion at the selected hand screen."""
import json
import os
from pathlib import Path
import selectors
import sys
import time


def compact(raw):
    g=raw['game_state'];c=g.get('combat_state',{});s=g.get('screen_state',{})
    def cards(ls):return [[k['id'],k['upgrades']] for k in ls]
    return dict(seed=g['seed'],screen=g['screen_type'],floor=g['floor'],hp=g['current_hp'],gold=g['gold'],
      energy=c.get('player',{}).get('energy'),block=c.get('player',{}).get('block'),hand=cards(c.get('hand',[])),
      shown=cards(s.get('hand',[])),selected=cards(s.get('selected',[])),discard=cards(c.get('discard_pile',[])),
      draw=sorted(cards(c.get('draw_pile',[]))),monsters=[[m['id'],m['current_hp'],m['block']] for m in c.get('monsters',[])],
      belt=[b['id'] for b in g['potions']],choices=g.get('choice_list',[]))


def main(folder):
    root=Path(folder);jobs=json.loads((root/'inputs.json').read_text());index=-1;records=[];receipt=[];last=None
    def save(status,**kwargs):
        tmp=root/'p.tmp';tmp.write_text(json.dumps(dict(status=status,index=index,steps=records,potion=receipt,**kwargs)));tmp.replace(root/'p.json')
    def send(cmd): print(cmd,flush=True)
    def hand(g):return [[k['uuid'],k['id']] for k in g['screen_state']['selected']]
    def snapshot(raw):return dict(raw=dict(available_commands=raw["available_commands"],game_state={k:raw["game_state"][k] for k in ("seed","act","floor","current_hp","max_hp","room_phase","screen_type","screen_state","potions","choice_list") if k in raw["game_state"]}),max_hp=raw["game_state"]["max_hp"],room_phase=raw["game_state"].get("room_phase"),state=compact(raw),physical_selected=hand(raw['game_state']) if raw['game_state']['screen_type']=='HAND_SELECT' else [],
      actual_hand=[[k['uuid'],k['id']] for k in raw['game_state'].get('combat_state',{}).get('hand',[])],
      discard_uuids=[k['uuid'] for k in raw['game_state'].get('combat_state',{}).get('discard_pile',[])],
      powers=[[ (p["id"],p["amount"]) for p in m["powers"]] for m in raw["game_state"].get("combat_state",{}).get("monsters",[])],
      potion_slots=raw['game_state']['potions'],commands=raw['available_commands'])
    send('ready');ready=selectors.DefaultSelector();ready.register(sys.stdin,selectors.EVENT_READ);buf=bytearray()
    smoked=None;lastquery=time.monotonic();deadline=lastquery+60;latest=None
    while time.monotonic()<deadline:
        if time.monotonic()-lastquery>3:send('state');lastquery=time.monotonic()
        if not ready.select(.2):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,rest=buf.partition(b'\n');buf=bytearray(rest)
            try:raw=json.loads(line)
            except ValueError:continue
            if not raw.get('ready_for_command'):continue
            if index<0:
                if raw.get('in_game') is False and 'start' in raw['available_commands']:
                    send('start THE_SILENT 20 F');index=0
                continue
            if not raw.get('in_game'):continue
            cur=compact(raw);latest=cur;g=raw['game_state']
            if index<len(jobs):
                if cur!=jobs[index]['before']:continue
                job=jobs[index];cmd=job['command']
                if g['screen_type']=='HAND_SELECT':
                    if 110<=job['aid']<120:cmd='key CARD_'+str(job['aid']-109)
                    elif job['aid']==172:cmd='key CONFIRM'
                records.append(dict(archived=job['index'],command=cmd,screen=cur['screen'],floor=cur['floor'],hp=cur['hp']))
            elif index==len(jobs):
                if cur['screen']!='HAND_SELECT' or cur['belt']!=['Fruit Juice','SmokeBomb']:continue
                receipt.append(snapshot(raw));cmd='potion use 1'
            elif index==len(jobs)+1:
                if cur['screen']!='HAND_SELECT':
                    receipt.append(snapshot(raw));save('settled',used_while_escaping=False);return
                if cur['belt']!=['Fruit Juice','Potion Slot']:continue
                receipt.append(snapshot(raw));cmd='potion use 0'
            else:
                if cur['screen']=='HAND_SELECT' and cur['belt']==['Potion Slot','Potion Slot'] and len(receipt)==2:
                    receipt.append(snapshot(raw))
                if cur['screen']!='COMBAT_REWARD':continue
                receipt.append(snapshot(raw));save('settled',used_while_escaping=cur['belt']==['Potion Slot','Potion Slot']);return
            time.sleep(.02 if index>=len(jobs) else .25);send(cmd);index+=1;deadline=time.monotonic()+33;save('running')
    save('no_matching_state',expected=jobs[index]['before'] if 0<=index<len(jobs) else None,actual=latest)

if __name__=='__main__':main(sys.argv[1])
