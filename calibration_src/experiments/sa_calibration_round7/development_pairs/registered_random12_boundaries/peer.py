"""Check the registered prefix in the live game before trying another input."""
from pathlib import Path
import json,os,selectors,sys,time

def faces(cards):return [(c['id'],c.get('upgrades')) for c in cards]
# SHARED_SIGNATURE

def run(root):
    cfg=json.loads((root/'plan').read_bytes());records=cfg['records']
    reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    i=0;started=False;pending=b'';last_query=0;first=None;attempt=False;before=None;response=None;last=None
    deadline=time.monotonic()+150
    def write(status,updates=(),after=None):
        t=root/'result.tmp'
        t.write_text(json.dumps(dict(status=status,executed=i,button=cfg['button'],response=response,
                                     before=before,after=after,updates=updates,last=last,rows=[])))
        t.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>=last_query:
            print('state',flush=True);last_query=time.monotonic()+(.15 if i==len(records) else .8)
        if not reader.select(.1):continue
        block=os.read(sys.stdin.fileno(),65536)
        if not block:return write('closed')
        pending+=block
        while b'\n' in pending:
            line,_,pending=pending.partition(b'\n')
            try:packet=json.loads(line)
            except ValueError:continue
            if packet.get('error'):
                if not attempt:return write('prefix_rejected')
                response=packet['error'];print('state',flush=True);continue
            if not packet.get('ready_for_command'):continue
            if not packet.get('in_game'):
                if not started and 'start' in packet['available_commands']:
                    started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if i<len(records):
                ref=records[i];actual=signature(packet);wanted=signature(ref['before']['raw'])
                if actual!=wanted:
                    last=dict(index=i,fields=[k for k,(a,b) in enumerate(zip(actual,wanted)) if a!=b]);continue
                print(ref['command'],flush=True);i+=1;deadline=time.monotonic()+100
                continue
            if first is None:
                if signature(packet)!=signature(records[-1]['after']['raw']):continue
                if not (root/'updates').exists():continue
                ticks=(root/'updates').read_bytes().splitlines()
                try:row=json.loads(ticks[-1])
                except (IndexError,ValueError):continue
                if row['floor']!=packet['game_state']['floor']:continue
                first=row['tick'];before=packet;write('running')
                if cfg['button']:
                    attempt=True;print(cfg['button'],flush=True)
                continue
            ticks=[json.loads(line) for line in (root/'updates').read_bytes().splitlines() if line.endswith(b'}')]
            after=[r for r in ticks if r['tick']>=first]
            if not after or after[-1]['tick']-first<130:continue
            if attempt and response is None:
                old=[p['id'] for p in before['game_state']['potions']]
                new=[p['id'] for p in packet['game_state']['potions']]
                response='inventory_changed' if old!=new else 'command_without_inventory_change'
            return write('settled',after,packet)
    write('timeout')

if __name__=='__main__':run(Path(sys.argv[1]))
