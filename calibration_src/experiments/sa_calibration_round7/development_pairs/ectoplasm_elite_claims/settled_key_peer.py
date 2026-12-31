"""Drive the real reward buttons in a controlled elite reward room and record observed results."""
import json, os, selectors, sys, time
from pathlib import Path

def run(root):
    plan=json.loads((root/'plan').read_text())
    choices=plan['choices']
    stream=selectors.DefaultSelector()
    stream.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray(); rows=[]; early=[]; started=False; last=None
    def save(status):
        tmp=root/'result.tmp'
        tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last,early_after=early)))
        tmp.replace(root/'result')
    print('ready',flush=True)
    deadline=time.monotonic()+60
    queried=0
    while time.monotonic()<deadline:
        if time.monotonic()-queried>2:
            print('state',flush=True);queried=time.monotonic()
        if not stream.select(.18):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:raw=json.loads(line)
            except ValueError:continue
            cmds=raw.get('available_commands',[])
            if not raw.get('ready_for_command'):continue
            if not raw.get('in_game'):
                if not started and 'start' in cmds:
                    print('start THE_SILENT 20 '+plan['display'],flush=True);started=True
                continue
            g=raw['game_state']
            last=dict(floor=g['floor'],screen=g['screen_type'],options=g.get('choice_list',[]),
                      hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],
                      relics=[v['id'] for v in g['relics']],deck=[(v['id'],v['upgrades']) for v in g['deck']],
                      commands=cmds,rewards=g.get('screen_state',{}).get('rewards'),keys=g.get('public_run_keys'),cards=[[c['id'],c['upgrades']] for c in g.get('screen_state',{}).get('cards',[])],belt=[p['id'] for p in g['potions']])
            last['belt_permissions']=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']]
            if (root/'keys').is_file():last['keys']=json.loads((root/'keys').read_bytes())
            if last['floor']!=plan['floor']:continue
            old=rows[-1] if rows else None
            if last['screen'] not in ('CARD_REWARD','COMBAT_REWARD') or old and old['options']==last['options'] and old['screen']==last['screen']:continue
            if len(rows)==len(choices):
                if choices[-1]=='sapphire_key' and (not last.get('keys') or not last['keys'][2]):
                    if not early:early.append(last);save('running')
                    continue
                rows.append(last);save('settled');return
            label=choices[len(rows)]
            if label.startswith('@') and last['screen']=='CARD_REWARD':label=last['options'][int(label[1:])]
            if label not in last['options'] or 'choose' not in cmds:
                save('running');continue
            aid=last['options'].index(label)
            rows.append(dict(**last,sent='choose '+str(aid),selected=label))
            save('running');print('choose '+str(aid),flush=True);deadline=time.monotonic()+26
    save('incomplete')
if __name__=='__main__':run(Path(sys.argv[1]))
