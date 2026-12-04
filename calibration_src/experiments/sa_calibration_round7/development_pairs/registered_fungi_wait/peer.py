"""Replay archived inputs from Neow; perform observations for 300 updates without another game command."""
import json,os,selectors,sys,time
from pathlib import Path

def faces(cards):return [(x['id'],x.get('upgrades')) for x in cards]
def signature(raw):
    g=raw['game_state'];s=g['screen_state'];c=g.get('combat_state') or {}
    p=c.get('player',{});m=c.get('monsters',[])
    return (g['screen_type'],g['floor'],g['act'],g['current_hp'],g['gold'],g.get('choice_list',[]),
      faces(g['deck']),[(x['id'],x['counter']) for x in g['relics']],[x['id'] for x in g['potions']],
      c.get('turn'),p.get('block'),p.get('energy'),[(x['id'],x['current_hp'],x['block'],x['is_gone']) for x in m],
      [faces(c.get(k,[])) for k in ('hand','draw_pile','discard_pile','exhaust_pile')],
      faces(s.get('selected',[])),sorted(raw['available_commands']))

def run(root):
    cfg=json.loads((root/'plan').read_bytes());src=cfg['records'];out=[];poll=selectors.DefaultSelector();poll.register(sys.stdin,selectors.EVENT_READ)
    started=False;buf=b'';sent=0;unt=time.monotonic()+130;nextpoll=0;last=None;first=None;wire=[];holds={}
    def save(status):
        temp=root/'result.tmp';temp.write_text(json.dumps(dict(status=status,executed=out,holds=holds,wire=wire,last=last,rows=[])));temp.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<unt:
        if time.monotonic()>nextpoll:print('state',flush=True);nextpoll=time.monotonic()+(.15 if sent>=98 else 1.2)
        if not poll.select(.1):continue
        block=os.read(sys.stdin.fileno(),65536)
        if not block:return save('source_ended')
        buf+=block
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):last=q['error'];return save('rejected')
            if not q.get('ready_for_command'):continue
            if not q.get('in_game'):
                if not started and 'start' in q['available_commands']:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            target=src[sent]['before']['raw'] if sent<len(src) else src[-1]['after']['raw']
            a=signature(q);b=signature(target)
            if a!=b:
                last={'sent':sent,'different':[(k,x,y) for k,(x,y) in enumerate(zip(a,b)) if x!=y]};continue
            if sent in (99,100):
                measured=root/'updates'
                if not measured.is_file():continue
                try:t=json.loads(measured.read_text().splitlines()[-1])
                except (ValueError,IndexError):continue
                g=q['game_state'];c=g['combat_state'];seen=g['screen_state'].get('selected',[])
                if t['ui']!=g['screen_type'] or (t['ui']=='HAND_SELECT' and t['selected']!=[x['uuid'] for x in seen]):continue
                if t['actors'][1]['powers']!={x['id']:x['amount'] for x in c['monsters'][1]['powers']}:continue
                wire.append({'sent':sent,'native_tick':t['frame'],'raw':q})
                if first is None:first=t['frame']
                if t['frame']-first<300:continue
                holds[str(sent)]=[first,t['frame']];first=None
                if sent==100:
                    data=[json.loads(z) for z in measured.read_text().splitlines() if z.endswith('}')]
                    temp=root/'result.tmp';temp.write_text(json.dumps(dict(status='settled',executed=out,holds=holds,wire=wire,updates=data,rows=[])));temp.replace(root/'result');return
            x=src[sent];cmd=x['command'];out.append(dict(index=x['index'],command=cmd));sent+=1
            if sent in (1,30,60,90,98,99,100):save('running')
            print(cmd,flush=True);unt=time.monotonic()+80
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
