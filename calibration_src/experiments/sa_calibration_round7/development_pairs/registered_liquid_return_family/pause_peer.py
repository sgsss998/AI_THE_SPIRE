"""Record original command rights, UUIDs and the actual card-selection response."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'plan').read_bytes());sel=selectors.DefaultSelector();sel.register(sys.stdin,selectors.EVENT_READ)
    print('ready',flush=True);buf=b'';started=False;poll=0;rows=[];old=None;limit=time.monotonic()+120
    def save(status,frame):
        path=root/'result.partial'
        path.write_text(json.dumps(dict(status=status,rows=rows,last=frame,hold_observations=(json.loads((root/'hold_observations').read_bytes()) if (root/'hold_observations').exists() else []))))
        path.replace(root/'result')
    while time.monotonic()<limit:
        if time.monotonic()-poll>.6:print('state',flush=True);poll=time.monotonic()
        if not sel.select(.15):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:msg=json.loads(line)
            except ValueError:continue
            cmds=msg.get('available_commands',[])
            if msg.get('error'):save('rejected',msg['error']);return
            if not msg.get('ready_for_command'):continue
            if not msg.get('in_game'):
                if not started and 'start' in cmds:print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            g=msg['game_state'];view=g['screen_state'];cb=g.get('combat_state') or {};wp=root/'witness'
            if not (root/'prior_stable').is_file() or g['floor']!=cfg['floor'] or not wp.exists():continue
            w=json.loads(wp.read_bytes());screen=g['screen_type']
            if w['ui']!=screen or w['belt']!=[p['id'] for p in g['potions']] or w==old:continue
            hand=lambda cards:[c['uuid'] for c in cards]
            if screen=='HAND_SELECT' and (hand(view['hand'])!=[c[0] for c in w['hand']] or hand(view['selected'])!=[c[0] for c in w['selected']]):continue
            if len(w['enemies'])!=len(cfg['actors']):continue
            if not rows and (any((m['hp'],m['gone'])!=(t['hp'],not t['targetable']) for m,t in zip(w['enemies'],cfg['actors'])) or [c[1] for c in w['hand']]!=[c[0] for c in cfg['piles'][0]]):continue
            if any(m['hp']!=a['current_hp'] or m['gone']!=a['is_gone'] or m['powers']!={z['id']:z['amount'] for z in a['powers']} for m,a in zip(w['enemies'],cb['monsters'])):continue
            cmd=cfg['commands'][len(rows)];op=cmd.split()[0]
            if op in ('play','potion','stop','end'):
                if screen!='NONE' or 'end' not in cmds:continue
                if op=='play' and 'play' not in cmds or op=='potion' and 'potion' not in cmds:continue
            else:
                expected=cfg['screens'][len(rows)]
                if screen!=expected or op not in ('undo','replace') and op not in cmds:continue
            frame=dict(command=cmd,rights=cmds,screen=screen,menu=view,witness=w,actors=cb['monsters'],player=cb['player'],
                       inventory=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']],hp=g['current_hp'],maximum=g['max_hp'],gold=g['gold'],turn=cb['turn'],act=g['act'],floor=g['floor'],held=[[x['id'],x['counter']] for x in g['relics']],
                       wire=dict(available_commands=cmds,game_state=dict(screen_type=screen,screen_state=view,potions=g['potions'],combat_state={'hand':cb['hand'],'monsters':cb['monsters']})))
            wait=cfg.get('hold',{})
            if len(rows)==wait.get('after_actions'):
                sampled=wait.setdefault('observed',[])
                if not sampled:
                    sampled.append(frame)
                    wait['started']=time.monotonic()
                    old=w
                    continue
                if time.monotonic()-wait['started']<wait['seconds'] and all(x['powers']==y['powers'] for x,y in zip(sampled[0]['actors'],cb['monsters'])):continue
                sampled.append(frame)
                (root/'hold_observations').write_text(json.dumps(sampled))
            rows.append(frame);old=w;limit=time.monotonic()+30
            if op=='stop':save('settled',frame);return
            save('running',frame)
            if op in ('undo','replace'):
                tmp=root/'click.tmp';tmp.write_text(cmd);tmp.replace(root/'pick')
            else:print(cmd,flush=True)
    save('timed_out',{'waiting_for':cfg['commands'][len(rows)]})
if __name__=='__main__':run(Path(sys.argv[1]))
