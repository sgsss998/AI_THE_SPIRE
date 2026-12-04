import json,os,selectors,sys,time
from pathlib import Path

def faces(cards):return [(x['id'],x.get('upgrades')) for x in cards]
# SHARED_SIGNATURE

def run(root):
    cfg=json.loads((root/'plan').read_bytes());rows=cfg['rows']
    poll=selectors.DefaultSelector();poll.register(sys.stdin,selectors.EVENT_READ)
    i=0;pending=b'';started=False;requested=False;sent=False;before=None;fixed=None;last=None
    deadline=time.monotonic()+130;next_poll=0
    def write(status,after=None):
        observed=root/'observed'
        phases=[json.loads(z) for z in observed.read_bytes().splitlines() if z.endswith(b'}')] if observed.exists() else []
        p=root/'result.tmp';p.write_text(json.dumps(dict(status=status,executed=i,control_hp=cfg['delta'],
                before=before,fixed=fixed,after=after,phases=phases,last=last,rows=[])));p.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>=next_poll:
            print('state',flush=True);next_poll=time.monotonic()+(.15 if i==len(rows) else .9)
        if not poll.select(.1):continue
        data=os.read(sys.stdin.fileno(),65536)
        if not data:break
        pending+=data
        while b'\n' in pending:
            line,_,pending=pending.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):last=q['error'];return write('unexpected_rejection')
            if not q.get('ready_for_command'):continue
            if not q.get('in_game'):
                if not started and 'start' in q['available_commands']:
                    started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if i<len(rows):
                if signature(q)!=signature(rows[i]['before']['raw']):continue
                print(rows[i]['command'],flush=True);i+=1;deadline=time.monotonic()+90
                continue
            if not requested:
                if signature(q)!=signature(cfg['target']):continue
                before=q;requested=True;(root/'hold').write_bytes(b'1');continue
            g=q['game_state']
            if not sent:
                if not (root/'accepted').exists() or not (root/'observed').exists():continue
                if g['current_hp']!=1+cfg['delta'] or 'end' not in q['available_commands']:continue
                fixed=q;sent=True;print('end',flush=True);continue
            c=g.get('combat_state',{})
            if not cfg['delta'] and g['screen_type']=='GAME_OVER' or cfg['delta'] and c.get('turn',0)>2 and 'end' in q['available_commands']:
                return write('settled',q)
    write('timeout')

if __name__=='__main__':run(Path(sys.argv[1]))
