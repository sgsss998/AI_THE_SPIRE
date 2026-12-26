"""Operate physical potion slots and store original resources, inventory, options and permanent UUIDs."""
from pathlib import Path
import json, os, selectors, sys, time


def run(root):
    plan=json.loads((root/'plan').read_bytes()); rows=[]; previous=None; started=False; last=None
    selector=selectors.DefaultSelector();selector.register(sys.stdin, selectors.EVENT_READ)
    buf=bytearray(); asked=0
    def save(status):
        p=root/'result.tmp';p.write_text(json.dumps(dict(status=status,rows=rows,last=last)));p.replace(root/'result')
    print('ready',flush=True)
    while True:
        if time.monotonic()-asked>.7:print('state',flush=True);asked=time.monotonic()
        if not selector.select(.12):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:raw=json.loads(line)
            except ValueError:continue
            cmds=raw.get('available_commands',[])
            if not raw.get('ready_for_command'):continue
            if not raw.get('in_game'):
                if not started and 'start' in cmds:print('start THE_SILENT 20 '+plan['display'],flush=True);started=True
                continue
            g=raw['game_state'];ss=g.get('screen_state',{});opts=g.get('choice_list',[])
            if g['floor']!=(3 if plan['scene']=='smoke' else 4):continue
            now=dict(screen=g['screen_type'],phase=g['room_phase'],floor=g['floor'],options=opts,commands=cmds,
                     belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']],
                     relics=[[r['id'],r['counter']] for r in g['relics']],gold=g['gold'],hp=[g['current_hp'],g['max_hp']],
                     rewards=ss.get('rewards'),event=ss.get('event_id'),deck=[[c['uuid'],c['id'],c['upgrades']] for c in g['deck']],
                     monsters=[m['id'] for m in (g.get('combat_state') or {}).get('monsters',[])])
            last=now
            if now==previous:continue
            save('running')
            target=plan['script'][len(rows)];screen,command,hp,wallet,doubt,fruit=target
            if (now['screen']!=screen or now['hp']!=hp or now['gold']!=wallet or sum(c[1]=='Doubt' for c in now['deck'])!=doubt
                    or (now['belt'][1][0]=='Fruit Juice')!=fruit):continue
            if command=='stop':
                rows.append(now);save('settled');return
            if command.split()[0] not in cmds:continue
            if command=='potion use 0' and now['belt'][0][0]!='SmokeBomb':continue
            if command.startswith('potion') and not now['belt'][int(command.split()[2])][1 if ' use ' in command else 2]:continue
            rows.append(dict(now,sent=command));previous=now;save('running');print(command,flush=True)

if __name__=='__main__':run(Path(sys.argv[1]))
