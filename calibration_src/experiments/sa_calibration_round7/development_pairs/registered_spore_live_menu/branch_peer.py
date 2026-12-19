"""Replay the original from Neow, then exercise a different card at the very same decision."""
import json,os,selectors,sys,time
from pathlib import Path
def faces(cards):return [(c['id'],c.get('upgrades',0)) for c in cards]
def signature(raw):
    g=raw['game_state'];s=g['screen_state'];b=g.get('combat_state') or {};p=b.get('player',{})
    return (g['screen_type'],g['floor'],g['act'],g['current_hp'],g['gold'],g.get('choice_list',[]),faces(g['deck']),
            [(r['id'],r['counter']) for r in g['relics']],[r['id'] for r in g['potions']],b.get('turn'),p.get('block'),p.get('energy'),
            [(m['id'],m['current_hp'],m['block'],m['is_gone']) for m in b.get('monsters',[])],
            [faces(b.get(k,[])) for k in ('hand','draw_pile','discard_pile','exhaust_pile')],faces(s.get('selected',[])),sorted(raw['available_commands']))
def run(root):
    plan=json.loads((root/'plan').read_bytes());history=plan['prefix'];card=plan['card'];pos=0;started=False;before=None;last=None
    selector=selectors.DefaultSelector();selector.register(sys.stdin,selectors.EVENT_READ);buf=b'';deadline=time.monotonic()+130;poll=0
    def save(status,after=None):
        p=root/'result.tmp';p.write_text(json.dumps(dict(status=status,prefix=pos,before=before,after=after,last=last,rows=[])));p.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>=poll:print('state',flush=True);poll=time.monotonic()+.65
        if not selector.select(.1):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):last=q['error'];return save('rejected')
            if not q.get('ready_for_command'):continue
            if not q.get('in_game'):
                if not started and 'start' in q['available_commands']:print('start THE_SILENT 20 '+plan['display'],flush=True);started=True
                continue
            if pos<len(history):
                source=history[pos]
                if signature(q)!=signature(source['before']['raw']):last={'step':pos+1,'actual':signature(q),'expected':signature(source['before']['raw'])};continue
                pos+=1;print(source['command'],flush=True);deadline=time.monotonic()+90;continue
            if before is None:
                if signature(q)!=signature(history[-1]['after']['raw']):continue
                before=q;print('play '+str(card+1),flush=True);deadline=time.monotonic()+45;continue
            g=q['game_state'];b=g.get('combat_state',{})
            if g['floor']!=4 or not b or b['player']['energy']!=before['game_state']['combat_state']['player']['energy']-1:continue
            source=before['game_state']['combat_state']['hand'][card]
            if card==2 and g['screen_type']!='HAND_SELECT':continue
            if card==3 and (g['screen_type']!='NONE' or source['uuid'] not in {c['uuid'] for c in b['discard_pile']}):continue
            return save('settled',q)
    save('timed_out')
if __name__=='__main__':run(Path(sys.argv[1]))
