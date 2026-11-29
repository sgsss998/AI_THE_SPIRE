"""Use only the original CommunicationMod protocol. Each input waits for the actual effect or explicit denial."""
import json,os,selectors,sys,time
from pathlib import Path

def play(root):
    cfg=json.loads((root/'plan').read_bytes());reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];pending=None;started=False;asked=0;expected=7;mode='start';deadline=time.monotonic()+113
    def send(text): print(text,flush=True)
    def save(status):
        f=root/'result-tmp';f.write_text(json.dumps(dict(status=status,rows=rows,pending=pending,mode=mode,expected=expected)));f.replace(root/'result')
    def advance(n):
        temp=root/'advance.tmp';temp.write_text(str(n));temp.replace(root/'advance')
    send('ready')
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1:send('state');asked=time.monotonic()
        if not reader.select(.2):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            raw,_,buf=buf.partition(b'\n')
            try:m=json.loads(raw)
            except ValueError:continue
            if m.get('error') and pending and mode=='deny':
                rows.append(dict(count=expected,mode='denied',input=pending,error=m['error']));pending=None;mode='positive';save('running');continue
            if not m.get('ready_for_command'):continue
            if not m.get('in_game'):
                if not started and 'start' in m['available_commands']:send('start THE_SILENT 20 '+cfg['display']);started=True
                continue
            native=m['game_state'];combat=native.get('combat_state') or {};actors=combat.get('monsters') or []
            if len(actors)!=expected or not (root/'wave').exists():continue
            wave=json.loads((root/'wave').read_bytes());actual=wave['actors'];hand=combat['hand']
            if len(actual)!=expected or [(a['id'],a['current_hp']) for a in actors]!=[(a['id'],a['hp']) for a in actual]:continue
            def snapshot(phase,cmd):
                return dict(count=expected,mode=phase,input=cmd,actors=actual,random_pairs=wave['random_pairs'],card_rng=wave['card_rng'],
                            available=m['available_commands'],native=dict(combat_state=dict(monsters=actors,hand=hand),potions=native['potions']))
            if mode=='start' and expected==7:
                rows.append(snapshot('prior',None));advance(expected);expected=9;save('running');continue
            if 'play' not in m['available_commands'] and mode!='result':continue
            wanted={9:'Strike_G',11:'Dagger Spray',13:'Bouncing Flask'}[expected]
            card=next((i+1 for i,c in enumerate(hand) if c['id'].replace(' ','').lower()==wanted.replace(' ','').lower() and c['is_playable']),None)
            if mode=='start' and expected==9:
                if not card:continue
                dead=next(i for i,a in enumerate(actual) if a['dead']);pending=f'play {card} {dead}';rows.append(snapshot('target_removed',pending));mode='deny';send(pending);save('running');continue
            if mode=='start' or mode=='positive':
                if not card:continue
                pending=f'play {card}'+('' if expected in (11,13) else ' '+str(expected-1));rows.append(snapshot('play',pending));mode='result';send(pending);save('running');continue
            if mode=='result':
                last=rows[-1]['actors'];change=sum(a['poison']-b['poison'] for a,b in zip(actual,last)) if expected==13 else sum(b['hp']-a['hp'] for a,b in zip(actual,last))
                if change<=0:continue
                if expected==13 and change<9:continue
                if expected==11 and change<32:continue
                rows.append(snapshot('settled',None));pending=None;mode='start'
                if expected==13:save('settled');return
                advance(expected);expected+=2;save('running')
    save('unmatched')
if __name__=='__main__':play(Path(sys.argv[1]))
