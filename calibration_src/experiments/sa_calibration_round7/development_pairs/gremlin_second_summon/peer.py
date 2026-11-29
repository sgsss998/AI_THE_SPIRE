import json,os,selectors,sys,time
from pathlib import Path
def play(root):
    cfg=json.loads((root/'plan').read_bytes());target=cfg['target'];reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    buffer=bytearray();rows=[];last=None;opened=False;asked=0;limit=time.monotonic()+105
    def send(cmd):print(cmd,flush=True)
    def save(status):
        f=root/'result.tmp';f.write_text(json.dumps(dict(status=status,rows=rows,last=last)));f.replace(root/'result')
    send('ready')
    while time.monotonic()<limit:
        if time.monotonic()-asked>1.2:send('state');asked=time.monotonic()
        if not reader.select(.2):continue
        buffer+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:message=json.loads(line)
            except ValueError:continue
            if not message.get('ready_for_command'):continue
            if not message.get('in_game'):
                if not opened and 'start' in message['available_commands']:send('start THE_SILENT 20 '+cfg['display']);opened=True
                continue
            combat=message['game_state'].get('combat_state') or {};m=combat.get('monsters',[])
            last=dict(floor=message['game_state']['floor'],screen=message['game_state']['screen_type'],ids=[a['id'] for a in m],hp=[a['current_hp'] for a in m],hand=[(a['id'],a['is_playable']) for a in combat.get('hand',[])],commands=message['available_commands']);save('running')
            if len(m)!=7 or 'play' not in message['available_commands'] and not rows or not (root/'objects').is_file():continue
            objects=json.loads((root/'objects').read_bytes())
            if [x['hp'] for x in objects]!=[a['current_hp'] for a in m]:continue
            hp=[a['current_hp'] for a in m];hand=combat['hand'];record=dict(hp=hp,objects=objects,hand=[[a['id'],a['is_playable']] for a in hand],available=message['available_commands'])
            if not rows:
                index=next((j+1 for j,a in enumerate(hand) if a['id']=='Strike_G' and a['is_playable']),None)
                if index is None:continue
                cmd=f'play {index} {target}';rows.append(dict(**record,command=cmd));save('running');send(cmd);continue
            if len(hand)<len(rows[0]['hand']) and rows[0]['hp']!=hp:
                rows.append(dict(**record,command=None));save('settled');return
    save('unmatched')
if __name__=='__main__':play(Path(sys.argv[1]))
