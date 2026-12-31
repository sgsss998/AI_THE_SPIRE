"""Use only original UI commands. Each grid input identifies its permanent card by original UUID."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'plan').read_bytes());plan=cfg['choices'];opened=False;origin={};rows=[];started=False;previous=None;cursor=0
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=b'';asked=0;until=time.monotonic()+140
    def write(status,**detail):
        t=root/'result.tmp';t.write_text(json.dumps(dict(status=status,rows=rows,**detail)));t.replace(root/'result')
    def send(now,cmd):
        nonlocal previous
        rows.append(dict(now,command=cmd));previous=now;write('running');print(cmd,flush=True)
    print('ready',flush=True)
    while time.monotonic()<until:
        if time.monotonic()-asked>1:print('state',flush=True);asked=time.monotonic()
        if not rd.select(.15):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:raw=json.loads(line)
            except ValueError:continue
            if raw.get('error'):write('failed',error=raw['error']);return
            if not raw.get('ready_for_command'):continue
            rights=raw['available_commands']
            if not raw.get('in_game'):
                if not started and 'start' in rights:started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            g=raw['game_state'];ui=g['screen_type'];ss=g['screen_state']
            if g['floor']!=cfg['stats'][3]:continue
            deck=g['deck'];ids=[x['uuid'] for x in deck];assert len(ids)==len(set(ids))
            if not origin:
                if ui!='BOSS_REWARD':continue
                origin={uid:i for i,uid in enumerate(ids)}
            cards=ss.get('cards',[]) if ui=='GRID' else [];sel=ss.get('selected_cards',ss.get('selected',[])) if ui=='GRID' else []
            now=dict(screen=ui,hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],floor=g['floor'],relics=[[r['id'],r['counter']] for r in g['relics']],
                deck=[[x['id'],x['upgrades'],x['uuid']] for x in deck],shown=[origin[x['uuid']] for x in cards],selected=[origin[x['uuid']] for x in sel],
                belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']],confirm=bool(ss.get('confirm_up')),rights=rights,choices=g.get('choice_list',[]),chose=None)
            if cfg.get('watch_bottle'):
                path=root/'bottle_observer'
                if not path.exists():continue
                ref=json.loads(path.read_bytes());now['bottle']=ref
                if ui=='GRID' and ref['screen']!='GRID':continue
                if ui in ('CHEST','NONE') and ref['screen']=='GRID':continue
            trace=root/'observed_rng'
            if not trace.exists():continue
            now['rng']=json.loads(trace.read_bytes())
            if previous and all(previous.get(k)==v for k,v in now.items() if k!='chose'):continue
            if not opened:
                if ui!='BOSS_REWARD' or 'choose' not in rights:continue
                display=g['choice_list'];idx=next(i for i,n in enumerate(display) if n.lower()=='astrolabe')
                assert idx==cfg["astrolabe_slot"];send(now,'choose '+str(idx));opened=True
            elif cursor<len(plan):
                if ui!='GRID' or 'choose' not in rights:continue
                physical=plan[cursor]
                if physical=='discard':
                    if not now['belt'][0][2]:write('failed',missing=physical,screen=now);return
                    send(now,'potion discard 0');cursor+=1;continue
                if physical not in now['shown']:write('failed',missing=physical,screen=now);return
                index=now['shown'].index(physical);now['chose']=physical;send(now,'choose '+str(index));cursor+=1
            elif ui=='GRID':
                if 'confirm' in rights:send(now,'confirm')
            elif ui in ('CHEST','NONE') and len(deck)==len(origin) and sum(uid not in origin for uid in ids)==3:
                if cfg.get('exhaustive') and not (root/'matrix').exists():continue
                rows.append(now)
                details=dict(matrix=(root/'matrix').read_text().splitlines()) if cfg.get('exhaustive') else {}
                write('settled',**details);return
    write('incomplete',cursor=cursor,previous=previous)
if __name__=='__main__':run(Path(sys.argv[1]))
