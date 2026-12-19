import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'start').read_bytes());plan=cfg['plan'];pipe=selectors.DefaultSelector();pipe.register(sys.stdin,selectors.EVENT_READ)
    buffer=bytearray();rows=[];started=False;previous=None;probe=False;errors=[];diagnostic={};poll=0;deadline=time.monotonic()+100
    def save(status,error=None):
        target=root/'result.tmp';target.write_text(json.dumps(dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)));target.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>poll:print('state',flush=True);poll=time.monotonic()+1
        if not pipe.select(.18):continue
        buffer.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:d=json.loads(line)
            except ValueError:continue
            if d.get('error'):
                if not probe:return save('failed',d['error'])
                errors.append(dict(at=len(rows)-1,message=d['error']));probe=False;previous=None;print('state',flush=True);continue
            if not d.get('ready_for_command') or probe:continue
            commands=d.get('available_commands',[])
            if not d.get('in_game'):
                if not started and 'start' in commands:print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            g=d['game_state'];page=g['screen_type'];choices=g.get('choice_list') or []
            diagnostic=dict(page=page,commands=commands,choices=choices)
            if g['floor']!=cfg['stats'][3] or page not in ('SHOP_SCREEN','SHOP_ROOM') or not (root/'witness').exists():continue
            facts=json.loads((root/'witness').read_bytes())
            if facts['room']!='ShopRoom' or facts['gold']!=g['gold'] or facts['prism']!=any(r['id']=='PrismaticShard' for r in g['relics']):continue
            state=dict(page=page,commands=commands,choices=choices,shop=g['screen_state'],physical=facts,
                       hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],relics=[[r['id'],r['counter']] for r in g['relics']],
                       deck=[[c['id'],c['upgrades'],c['uuid']] for c in g['deck']],belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']])
            if state==previous:continue
            label=plan[len(rows)] if len(rows)<len(plan) else None
            if label is None:
                rows.append(dict(state,label=None));return save('settled')
            if label=='open':cmd='choose '+str(choices.index('shop'))
            elif label=='leave':cmd='leave'
            elif label.startswith('drop'):cmd='potion discard '+label[-1]
            elif label.startswith('try'):cmd='potion use '+label[-1];probe=True
            else:
                if label not in choices:return save('failed',(label,diagnostic))
                cmd='choose '+str(choices.index(label))
            if cmd.split()[0] not in commands:return save('failed',(label,diagnostic))
            rows.append(dict(state,cmd=cmd,label=label));previous=state;save('running');print(cmd,flush=True);deadline=time.monotonic()+45
    save('failed','Shop input timed out')
if __name__=='__main__':run(Path(sys.argv[1]))
