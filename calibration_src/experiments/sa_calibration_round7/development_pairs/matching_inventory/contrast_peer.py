"""Play two physical board positions in the unmodified Gremlin Match Game screen."""
from pathlib import Path
import json,os,selectors,sys,time
def play(root):
    cfg=json.loads((root/'plan').read_text());rows=[];started=False;last=None
    def save(status):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last)));tmp.replace(root/'result')
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=bytearray()
    print('ready',flush=True);deadline=time.monotonic()+90;asked=0;target=None
    while time.monotonic()<deadline:
        if time.monotonic()-asked>2:print('state',flush=True);asked=time.monotonic()
        if not rd.select(.15):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:state=json.loads(line)
            except ValueError:continue
            if not state.get('ready_for_command'):continue
            if not state.get('in_game'):
                if not started and 'start' in state['available_commands']:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            g=state['game_state'];opts=g.get('choice_list',[]);idx=sum(not r.get('sent','').startswith('potion') for r in rows)
            if g['floor']!=cfg['floor'] or g['screen_type']!='EVENT':continue
            board=json.loads((root/'board').read_bytes()) if (root/'board').exists() else None
            last=dict(options=opts,board=board,deck=[[p['id'],p['upgrades']] for p in g['deck']],relics=[r['id'] for r in g['relics']],hp=[g['current_hp'],g['max_hp'],g['gold']])
            last['relic_counters']=[[r['id'],r['counter']] for r in g['relics']]
            last['belt']=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']]
            save('running')
            if cfg['drop'] is not None and idx==0:
                pot=last['belt'][cfg['drop']]
                if not rows:
                    if opts!=['continue'] or pot[0]=='Potion Slot' or pot[1:]!=[False,True]:continue
                    cmd='potion discard '+str(cfg['drop'])
                    rows.append(dict(**last,sent=cmd));save('running');print(cmd,flush=True);continue
                if pot[0]!='Potion Slot':continue
            if idx<2:
                if opts!=(['continue'] if idx==0 else ['play']):continue
                sel=0
            elif idx<4:
                if not board or len(opts)!=14-idx:continue
                if idx==2:
                    if board['visible']!=['back']*12:continue
                    pairs=[(a,b) for a in range(12) for b in range(a+1,12) if board['actual'][a]==board['actual'][b]]
                    if cfg['mode']=='miss':
                        target=next((a,b) for a in range(12) for b in range(12) if a!=b and board['actual'][a]!=board['actual'][b])
                    else:
                        target=next((a,b) for a,b in pairs if board['actual'][a]==cfg['wanted'])
                elif board['visible'][target[0]]!=board['actual'][target[0]]:continue
                physical=target[idx-2];visible=[i for i,face in enumerate(board['visible']) if face=='back']
                if opts!=['card'+str(i) for i in visible]:continue
                sel=visible.index(physical);last['clicked']=physical
            else:
                matched=cfg['mode']!='miss'
                delta=0 if cfg['mode'] in ('miss','blocked') else 1
                if not board or board['attempts']!=4 or len(opts)!=(10 if matched else 12) or len(last['deck'])!=len(rows[0]['deck'])+delta:continue
                rows.append(last);save('settled');return
            rows.append(dict(**last,sent='choose '+str(sel)));save('running')
            print('choose '+str(sel),flush=True);deadline=time.monotonic()+32
    save('incomplete')
if __name__=='__main__':play(Path(sys.argv[1]))
