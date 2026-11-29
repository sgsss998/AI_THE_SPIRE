"""Record original Explosive counters before and after an ordinary turn or an actual Vault card."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    plan=json.loads((root/'plan').read_bytes());source=selectors.DefaultSelector();source.register(sys.stdin,selectors.EVENT_READ)
    buffer=bytearray();last_poll=0;started=False;rows=[]
    def finish():
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status='settled',rows=rows)));tmp.replace(root/'result')
    print('ready',flush=True)
    while True:
        if time.monotonic()-last_poll>.6:print('state',flush=True);last_poll=time.monotonic()
        if not source.select(.2):continue
        buffer+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buffer:
            packet,_,buffer=buffer.partition(b'\n')
            try:r=json.loads(packet)
            except ValueError:continue
            if r.get('error'):raise ValueError(r['error'])
            if not r.get('ready_for_command'):continue
            if not r.get('in_game'):
                if not started and 'start' in r.get('available_commands',[]):
                    print('start THE_SILENT 20 '+plan['display'],flush=True);started=True
                continue
            g=r['game_state'];c=g.get('combat_state')
            if g['floor']!=42 or g['screen_type']!='NONE' or not c or 'end' not in r['available_commands']:continue
            turn=c['turn']
            if turn!=len(rows)+1:continue
            if not rows and [v['id'] for v in c['hand']]!=['Vault']:continue
            m=c['monsters']
            options=[(j,x['id'],x['move_id'],[p['amount'] for p in x['powers'] if p['id']=='Explosive'],x['is_gone']) for j,x in enumerate(m)]
            row=dict(turn=turn,enemies=options,hand=[x['id'] for x in c['hand']],hp=g['current_hp'],energy=c['player']['energy'])
            rows.append(row)
            if len(rows)==2 or not any(x[1]=='Exploder' for x in options):finish();return
            cmd='play 1' if plan['vault'] else 'end';row['command']=cmd;print(cmd,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]))
