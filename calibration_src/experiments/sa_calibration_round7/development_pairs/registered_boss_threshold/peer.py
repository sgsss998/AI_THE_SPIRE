"""Observe the original boss intent before and after its poison tick, then act on each live child."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    plan=json.loads((root/'plan').read_bytes());started=False;rows=[];last=None
    selector=selectors.DefaultSelector();selector.register(sys.stdin,selectors.EVENT_READ);buffer=b'';poll=0
    def save(status):
        turn=root/'boss_turn'
        record=dict(status=status,rows=rows,last=last,at_enemy_turn=json.loads(turn.read_bytes()) if turn.exists() else None)
        part=root/'result.part';part.write_text(json.dumps(record));part.replace(root/'result')
    print('ready',flush=True)
    deadline=time.monotonic()+105
    while time.monotonic()<deadline:
        if time.monotonic()>poll:print('state',flush=True);poll=time.monotonic()+.6
        if not selector.select(.15):continue
        buffer+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):last=r['error'];save('failed');return
            if not r.get('ready_for_command'):continue
            rights=r['available_commands']
            if not r.get('in_game'):
                if not started and 'start' in rights:
                    started=True;print('start THE_SILENT 20 '+plan['display'],flush=True)
                continue
            g=r['game_state'];c=g.get('combat_state') or {};actors=c.get('monsters',[]);player=c.get('player',{})
            row=dict(actors=[{k:m.get(k) for k in ('id','current_hp','max_hp','block','intent','move_id','move_base_damage',
                'move_adjusted_damage','move_hits','is_gone','half_dead','powers')} for m in actors],hp=g['current_hp'],block=player.get('block'),
                energy=player.get('energy'),turn=c.get('turn'),hand=[[a['id'],a['uuid']] for a in c.get('hand',[])],
                relics=[[x['id'],x['counter']] for x in g['relics']],commands=rights)
            last=row;hp=[m['current_hp'] for m in actors]
            if not rows:
                if hp!=[plan['hp']] or 'end' not in rights or [h[0] for h in row['hand']]!=['Slimed']:continue
                command='end'
            elif len(rows)==1 and (row['turn']==rows[0]['turn'] or 'play' not in rights):continue
            elif not plan['split']:
                if len(actors)!=1:save('unexpected split');return
                rows.append(row);save('settled');return
            elif len(actors)!=3:continue
            elif len(rows)==1:command='play 1 0'
            elif row['energy']!=rows[1]['energy']-(len(rows)-1):continue
            elif len(rows)==2:command='play 1 2'
            else:rows.append(row);save('settled');return
            rows.append(dict(row,command=command));save('running');print(command,flush=True)
    save('timeout')

if __name__=='__main__':run(Path(sys.argv[1]))
