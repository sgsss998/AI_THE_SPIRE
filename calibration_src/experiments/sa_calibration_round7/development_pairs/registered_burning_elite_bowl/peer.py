"""Drive real reward choices; retain the game's rejection of an attempt to drink."""
import json, os, selectors, sys, time
from pathlib import Path


def run(root):
    cfg=json.loads((root/'start').read_text());inputs=cfg['choices']
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];errors=[];last=None;started=False;probe=False;next_read=0
    deadline=time.monotonic()+100
    print('ready',flush=True)
    def finish(status,error=None):
        (root/'result.tmp').write_text(json.dumps(dict(status=status,error=error,rows=rows,errors=errors,chest_trace=json.loads((root/"chest_trace").read_bytes()) if (root/"chest_trace").exists() else None)))
        (root/'result.tmp').replace(root/'result')
    while time.monotonic()<deadline:
        if time.monotonic()>next_read:
            print('state',flush=True);next_read=time.monotonic()+1.5
        if not rd.select(.2):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:d=json.loads(line)
            except ValueError:continue
            if d.get('error'):
                if not probe:return finish('failed',d.get('error'))
                errors.append(dict(at=len(rows)-1,error=d['error']));probe=False;last=None;print('state',flush=True);continue
            if not d.get('ready_for_command'):continue
            commands=d.get('available_commands',[])
            if not d.get('in_game'):
                if not started and 'start' in commands:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            g=d['game_state'];screen=g['screen_type'];ss=g['screen_state']
            if g['floor']!=cfg['stats'][3] or screen not in ('CARD_REWARD','COMBAT_REWARD','MAP'):continue
            frame=dict(screen=screen,hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],floor=g['floor'],
                       deck=[[c['id'],c['upgrades'],c.get('uuid')] for c in g['deck']],relics=[[r['id'],r['counter']] for r in g['relics']],
                       belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']],commands=commands,options=g.get('choice_list',[]),
                       cards=[[c['id'],c['upgrades'],c.get('uuid')] for c in ss.get('cards',[])],rewards=ss.get('rewards'),bowl=ss.get('bowl_available'),skip=ss.get('skip_available'))
            if not (root/'keys').exists():continue
            frame['keys']=json.loads((root/'keys').read_bytes())
            if rows and rows[-1].get('label')=='key' and (not frame['keys'][1] or 'emerald_key' in frame['options']):continue
            if probe:continue
            if last and screen==last['screen'] and frame['options']==last['options'] and frame['belt']==last['belt']:continue
            if rows and rows[-1].get('label')=='leave' and screen!='MAP':continue
            if len(rows)==len(inputs):
                rows.append(frame);return finish('settled')
            label=inputs[len(rows)]
            if label.startswith('take'):
                cmd='choose '+str(int(label[4:]));assert screen=='CARD_REWARD'
            elif label in ('meal','shuriken'):
                rid={'meal':'MealTicket','shuriken':'Shuriken'}[label]
                slot=next((i for i,r in enumerate(frame['rewards'] or []) if r['reward_type']=='RELIC' and r['relic']['id']==rid),None)
                if slot is None:return finish('failed',(label,frame))
                cmd='choose '+str(slot)
            elif label in ('card','bowl','gold','potion','key','relic'):
                choice='emerald_key' if label=='key' else label
                if choice not in frame['options']:return finish('failed',(label,frame))
                cmd='choose '+str(frame['options'].index(choice))
            elif label=='back':cmd='skip'
            elif label=='leave':cmd='proceed'
            elif label.startswith('drop'):cmd='potion discard '+label[-1]
            elif label.startswith('try'):cmd='potion use '+label[-1];probe=True
            else:raise ValueError(label)
            if not label.startswith('try') and cmd.split()[0] not in commands:return finish('failed',(label,commands))
            last=frame;rows.append(dict(frame,label=label,cmd=cmd));print(cmd,flush=True)
            deadline=time.monotonic()+40
    finish('failed','timeout waiting for '+str(inputs[len(rows):]))
if __name__=='__main__':run(Path(sys.argv[1]))
