import json,os,selectors,sys,time
from pathlib import Path
# SHARED_SIGNATURE
def run(root):
    cfg=json.loads((root/'plan').read_text())
    seq=cfg['prefix'];target=cfg['target'];i=0;started=False;armed=False;states=[];buffer=b''
    sel=selectors.DefaultSelector();sel.register(sys.stdin,selectors.EVENT_READ)
    deadline=time.monotonic()+120;poll=0
    def save(status):
        trace=root/'updates'
        rows=[json.loads(line) for line in trace.read_bytes().splitlines() if line.endswith(b'}')] if trace.exists() else []
        data=dict(status=status,prefix=i,phases=rows,states=states)
        p=root/'result.tmp';p.write_text(json.dumps(data));p.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>=poll:print('state',flush=True);poll=time.monotonic()+(.15 if i==len(seq) else .9)
        if not sel.select(.1):continue
        buf=os.read(sys.stdin.fileno(),65536)
        if not buf:break
        buffer+=buf
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):return save('rejected')
            if not q.get('ready_for_command'):continue
            if not q.get('in_game'):
                if not started and 'start' in q['available_commands']:
                    started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if i<len(seq):
                if signature(q)!=signature(seq[i]['before']['raw']):continue
                print(seq[i]['command'],flush=True);i+=1;deadline=time.monotonic()+120;continue
            g=q['game_state'];screen=g['screen_type'];s=g['screen_state']
            if not states:
                if signature(q)!=signature(seq[-1]['after']['raw']):continue
                if not armed:(root/'hold').write_bytes(b'1');armed=True;continue
                if not (root/'updates').exists():continue
                states.append(q);print('play 3 '+str(target),flush=True);continue
            if len(states)==1 and screen=='HAND_SELECT' and not s['selected']:
                states.append(q);print('key CARD_3',flush=True);continue
            if len(states)==2 and screen=='HAND_SELECT' and len(s['selected'])==1:
                states.append(q);print('key CONFIRM',flush=True);continue
            if len(states)==3 and screen=='NONE' and 'end' in q['available_commands']:
                states.append(q);return save('settled')
    save('timed_out')
if __name__=='__main__':run(Path(sys.argv[1]))
