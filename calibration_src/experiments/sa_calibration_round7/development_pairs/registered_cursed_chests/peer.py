"""Use CommunicationMod to actually open the closed chest and select its real gold, key or relic."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'start').read_bytes());rows=[];before=cfg['before'];selector=selectors.DefaultSelector()
    selector.register(sys.stdin,selectors.EVENT_READ);partial=bytearray();started=False;sent=None;last={};last_query=0
    deadline=time.monotonic()+90
    def save(state):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=state,rows=rows,last=last)));tmp.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-last_query>.25:print('state',flush=True);last_query=time.monotonic()
        if not selector.select(.1):continue
        partial.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in partial:
            line,_,partial=partial.partition(b'\n')
            try:p=json.loads(line)
            except ValueError:continue
            if not p.get('ready_for_command'):continue
            cmds=p.get('available_commands',[])
            if not p.get('in_game'):
                if not started and 'start' in cmds:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            g=p['game_state']; f=root/'frame'
            if not (root/'closed').exists() or not f.exists() or g['floor']!=before['stats'][3]:continue
            mark=json.loads(f.read_bytes());screen=g['screen_type'];data=g['screen_state']
            now=dict(screen=screen,options=g.get('choice_list',[]),rows=data.get('rewards',[]),chest=data.get('chest_open'),
                     hp=[g['current_hp'],g['max_hp']],gold=g['gold'],deck=[[c['id'],c['upgrades']] for c in g['deck']],
                     relics=[[r['id'],r['counter']] for r in g['relics']],belt=[z['id'] for z in g['potions']],game=mark)
            last=now
            if sent is None:
                if screen!='CHEST' or now['chest'] is not False or 'open' not in now['options'] or 'choose' not in cmds:continue
                cmd='choose '+str(now['options'].index('open'));sent='open'
            elif sent=='open':
                if screen!='COMBAT_REWARD' or 'choose' not in cmds or mark['effects'] or mark['tick']<=rows[-1]['game']['tick']+90:continue
                kinds=[r['reward_type'] for r in now['rows']]
                if not {'RELIC','SAPPHIRE_KEY'}.issubset(kinds):continue
                target='GOLD' if 'GOLD' in kinds else cfg['claim']
                cmd='choose '+str(kinds.index(target));sent=target
            elif sent=='GOLD':
                kinds=[r['reward_type'] for r in now['rows']]
                if screen!='COMBAT_REWARD' or 'choose' not in cmds or 'GOLD' in kinds or cfg['claim'] not in kinds:continue
                cmd='choose '+str(kinds.index(cfg['claim']));sent=cfg['claim']
            else:
                if sent=='SAPPHIRE_KEY' and not mark['sapphire']:continue
                if sent=='RELIC' and len(now['relics'])!=len(before['held'])+1:continue
                if screen=='COMBAT_REWARD' and any(r['reward_type'] in ('RELIC','SAPPHIRE_KEY') for r in now['rows']):continue
                rows.append(now);save('settled');return
            rows.append(dict(now,sent=cmd,target=sent));save('running');print(cmd,flush=True)
            deadline=time.monotonic()+45
    save('incomplete')
if __name__=='__main__':run(Path(sys.argv[1]))
