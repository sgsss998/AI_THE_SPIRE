import json,os,sys,time,selectors
from pathlib import Path
START=3
def run(root):
    root=Path(root);reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    buffer=bytearray();rows=[];begun=False;last={};limit=time.monotonic()+110;poll=0
    def save(status):
        p=root/'hex-state.tmp';p.write_text(json.dumps(dict(status=status,last=last,rows=rows)));p.replace(root/'state')
    print('ready',flush=True)
    while time.monotonic()<limit:
        if time.monotonic()-poll>1:print('state',flush=True);poll=time.monotonic()
        if not reader.select(.14):continue
        buffer.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buffer:
            line,_,tail=buffer.partition(b'\n');buffer=bytearray(tail)
            try:q=json.loads(line)
            except ValueError:continue
            commands=q.get('available_commands',[])
            if not q.get('ready_for_command'):continue
            if not begun:
                if 'start' in commands:print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True);begun=True
                continue
            if not q.get('in_game'):continue
            game=q['game_state'];c=game.get('combat_state') or {};mon=c.get('monsters',[])
            if not mon or mon[0]['id']!='Hexaghost':continue
            boss=mon[0];hp=c['player']['current_hp'];block=c['player']['block']
            try:physical=json.loads((root/'hex-witness').read_text())
            except (OSError,ValueError):continue
            last=dict(hp=hp,turn=c['turn'],block=block,move=boss['move_id'],intent=[boss['move_adjusted_damage'],boss['move_hits']],physical=physical,game=game['screen_type'])
            save('running')
            if not rows:
                if hp!=START or block!=10 or (boss['move_id'],c['turn'])!=(4,15) or 'end' not in commands:continue
                if physical[:3]!=[hp,block,c['turn']]:continue
                rows.append(dict(snapshot=q,physical=physical,command='end'));save('running');print('end',flush=True);limit=time.monotonic()+40
            else:
                if START==3:
                    if game['screen_type']!='GAME_OVER' or hp!=0:continue
                elif c['turn']!=16 or 'end' not in commands:continue
                if physical[:3]!=[hp,block,c['turn']]:continue
                rows.append(dict(snapshot=q,physical=physical,command=None));save('settled');return
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
