"""Replay 138 archived commands at their matching gameplay states, then issue the predeclared branch."""
from pathlib import Path
import json,selectors,os,sys,time
def compact(raw):
    g=raw['game_state'];c=g.get('combat_state',{});v=g.get('screen_state',{})
    face=lambda cards:[[k['id'],k['upgrades']] for k in cards]
    return dict(seed=g['seed'],screen=g['screen_type'],floor=g['floor'],hp=g['current_hp'],max=g['max_hp'],gold=g['gold'],hand=face(c.get('hand',[])),
      draw=sorted(face(c.get('draw_pile',[]))),discard=face(c.get('discard_pile',[])),selected=face(v.get('selected',[])),energy=c.get('player',{}).get('energy'),
      block=c.get('player',{}).get('block'),belt=[p['id'] for p in g['potions']],enemies=[[m['id'],m['current_hp'],m['block']] for m in c.get('monsters',[])],
      cards=face(v.get('cards',[])),options=g.get('choice_list',[]))
def main(folder):
    root=Path(folder);cfg=json.loads((root/'inputs').read_text());jobs=cfg['jobs'];branch=cfg['branch'];index=-1;timeline=[];receipts=[];latest=None
    def save(status):
        q=root/'peer_temp';q.write_text(json.dumps(dict(status=status,index=index,timeline=timeline,receipts=receipts,latest=latest)));q.replace(root/'progress')
    ready=selectors.DefaultSelector();ready.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();print('ready',flush=True)
    deadline=time.monotonic()+90;asked=time.monotonic()
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.5:print('state',flush=True);asked=time.monotonic()
        if not ready.select(.15):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,b=buf.partition(b'\n');buf=bytearray(b)
            try:raw=json.loads(line)
            except ValueError:continue
            if not raw.get('ready_for_command'):continue
            if index<0:
                if not raw.get('in_game') and 'start' in raw['available_commands']:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);index=0
                continue
            if not raw.get('in_game'):continue
            cur=latest=compact(raw);g=raw['game_state']
            if index<len(jobs):
                if cur!=jobs[index]['before']:continue
                cmd=jobs[index]['command'];timeline.append([index+1,cmd])
            else:
                j=index-len(jobs)
                if j==0:
                    if [c[0] for c in cur['cards']]!=['Panacea','The Bomb','Violence'] or cur['belt'][0]!='PowerPotion':continue
                    cmd='potion '+('use' if branch=='drink' else 'discard')+' 0'
                elif j==1:
                    if cur['screen']!='CARD_REWARD' or cur['belt'][0]!='Potion Slot':continue
                    cmd='choose 0'
                elif j==2 and branch=='drink':
                    if cur['screen']!='CARD_REWARD' or cur['cards']==receipts[1]['compact']['cards']:continue
                    cmd='choose 1'
                else:
                    if cur['screen']!='NONE':continue
                    cmd=None
                log=root/'rng';points=log.read_text().splitlines() if log.exists() else []
                receipts.append(dict(compact=cur,potions=g['potions'],commands=raw['available_commands'],screen=g['screen_state'],
                   instances=[[k['id'],k['uuid'],k['cost']] for k in g.get('combat_state',{}).get('hand',[])],rng=points[-3:],did=cmd))
                if cmd is None:save('settled');return
            time.sleep(.25);print(cmd,flush=True);index+=1;deadline=time.monotonic()+26;save('running')
    save('unmatched')
if __name__=='__main__':main(sys.argv[1])
