"""Send actual game commands while Liquid Memories' discard grid is open; record each distinct decision."""
import json,os,selectors,sys,time
from pathlib import Path

CHOICE='use'
KIND='ExplosivePotion'
def main(folder):
    root=Path(folder);reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    buffer=bytearray();begun=False;rows=[];end=time.monotonic()+110;asked=0;latest={}
    def save(status):
        temp=root/'state.tmp';temp.write_text(json.dumps(dict(status=status,last=latest,rows=rows)))
        temp.replace(root/'state')
    print('ready',flush=True)
    while time.monotonic()<end:
        if time.monotonic()-asked>1.2:print('state',flush=True);asked=time.monotonic()
        if not reader.select(.14):continue
        buffer.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buffer:
            line,_,tail=buffer.partition(b'\n');buffer=bytearray(tail)
            try:msg=json.loads(line)
            except ValueError:continue
            commands=msg.get('available_commands',[])
            if not msg.get('ready_for_command'):continue
            if not begun:
                if 'start' in commands:
                    print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True);begun=True
                continue
            if not msg.get('in_game'):continue
            g=msg['game_state'];c=g.get('combat_state') or {};s=g.get('screen_type');view=g.get('screen_state',{})
            if g.get('floor')!=1:continue
            i=len(rows);belt=g['potions'];pile=c.get('discard_pile',[]);hand=c.get('hand',[])
            latest=dict(i=i,screen=s,room=g.get('room_phase'),keys=commands,belt=[(b['id'],b['can_use'],b['can_discard']) for b in belt],
                        hand=len(hand),discard=len(pile),view_keys=list(view),selected=len(view.get('selected',[])))
            save('running')
            if i<2:
                if s!='NONE' or 'play' not in commands or len(pile)!=i:continue
                card=next((j for j,k in enumerate(hand,1) if k['id']=='Defend_G' and k['is_playable']),None)
                if card is None:continue
                cmd=f'play {card}'
            elif i==2:
                if s!='NONE' or len(pile)!=2 or 'potion' not in commands:continue
                cmd='potion use 0'
            elif i==3:
                if s!='GRID' or 'choose' not in commands:continue
                if CHOICE=='baseline':cmd='choose 1'
                else:
                    assert belt[1]['can_discard']
                    behavior='use' if CHOICE=='use' and belt[1]['can_use'] else 'discard'
                    cmd='potion '+behavior+' 1'
            elif i==4 and CHOICE!='baseline':
                if s!='GRID' or 'choose' not in commands or belt[1]['id']!='Potion Slot':continue
                cmd='choose 1'
            elif s=='HAND_SELECT' and KIND=='GamblersBrew' and CHOICE=='use':
                if 'choose' in commands and not view.get('selected') and i==5:cmd='choose 0'
                elif 'key' in commands and len(view.get('selected',[]))==1 and i==6:cmd='key CONFIRM'
                else:continue
            else:
                if s not in ('NONE','COMBAT_REWARD','COMPLETE') or s=='NONE' and 'end' not in commands:continue
                rows.append(dict(snapshot=msg,command=None));save('settled');return
            rows.append(dict(snapshot=msg,command=cmd));save('running');print(cmd,flush=True);end=time.monotonic()+40
    save('unmatched')
if __name__=='__main__':main(sys.argv[1])
