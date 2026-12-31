"""Press real campfire and grid controls and match duplicate cards by native UUID."""
from pathlib import Path
import json,os,selectors,sys,time

def run(root):
    plan=json.loads((root/'plan').read_bytes())
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];started=False;asked=0;last=None;last_state=None
    def save(status):
        tmp=root/'result.tmp'
        tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last)))
        tmp.replace(root/'result')
    print('ready',flush=True);until=time.monotonic()+300
    while time.monotonic()<until:
        if time.monotonic()-asked>1:
            print('state',flush=True);asked=time.monotonic()
        if not rd.select(.15):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:raw=json.loads(line)
            except ValueError:continue
            if not raw.get('ready_for_command'):continue
            cmds=raw.get('available_commands',[])
            if not raw.get('in_game'):
                if not started and 'start' in cmds:
                    print('start THE_SILENT 20 '+plan['display'],flush=True);started=True
                continue
            g=raw['game_state']
            if g['floor']!=plan['stats'][3]:continue
            ui=g['screen_type'];ss=g.get('screen_state',{});deck=g['deck']
            refs={card['uuid']:j for j,card in enumerate(deck)}
            cards=ss.get('cards',[]) if ui=='GRID' else []
            selected=ss.get('selected_cards',[]) if ui=='GRID' else []
            opts=g.get('choice_list',[])
            now=dict(screen=ui,options=opts,commands=cmds,hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],
                     belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']],
                     relics=[[r['id'],r['counter']] for r in g['relics']],deck=[[c['uuid'],c['id'],c['upgrades']] for c in deck],
                     shown=[refs[c['uuid']] for c in cards],selected=[refs[c['uuid']] for c in selected],confirm=bool(ss.get('confirm_up')),
                     for_upgrade=bool(ss.get('for_upgrade')))
            last=now
            if now==last_state:continue
            save('running')
            if len(rows)==len(plan['script']):
                if ui=='GRID' or not any(c[2]!=v[2] for c,v in zip(now['deck'],rows[0]['deck'])):continue
                rows.append(now);save('settled');return
            target=plan['script'][len(rows)]
            if target=='smith':
                if ui!='REST' or 'smith' not in opts or 'choose' not in cmds:continue
                cmd='choose '+str(opts.index('smith'))
            elif target=='back':
                if ui!='GRID' or now['confirm'] or 'cancel' not in cmds:continue
                cmd='cancel'
            elif target=='undo':
                if ui!='GRID' or not now['confirm'] or 'key' not in cmds:continue
                cmd='key CANCEL'
            elif target=='confirm':
                if ui!='GRID' or not now['confirm'] or 'confirm' not in cmds:continue
                cmd='confirm'
            elif target.startswith('slot'):
                if ui!='GRID' or now['confirm'] or not cards or 'choose' not in cmds:continue
                pick=int(target[4:])%len(cards);cmd='choose '+str(pick)
                now=dict(now,chosen_position=now['shown'][pick])
            else:
                if ui!='GRID' or 'potion' not in cmds:continue
                cmd=target
            rows.append(dict(now,target=target,sent=cmd));last_state=last
            save('running');print(cmd,flush=True);until=time.monotonic()+90
    save('incomplete')
if __name__=='__main__':run(Path(sys.argv[1]))
