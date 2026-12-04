"""Retain actual original menus, rejected commands and the selected entity's copied card."""
from pathlib import Path
import json,os,selectors,sys,time

def run(root):
    cfg=json.loads((root/'plan').read_bytes());actions=cfg['script'];reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    buffer=bytearray();rows=[];rejected=[];boot=False;pending=False;previous=None;next_read=0;expires=time.monotonic()+100
    def save(status,why=None):
        path=root/'result.tmp';path.write_text(json.dumps(dict(status=status,error=why,rows=rows,rejected=rejected,trace=json.loads((root/'trace').read_bytes()) if (root/'trace').exists() else None)));path.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<expires:
        if time.monotonic()>next_read:print('state',flush=True);next_read=time.monotonic()+1
        if not reader.select(.2):continue
        buffer+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:message=json.loads(line)
            except ValueError:continue
            if message.get('error'):
                if not pending:return save('failed',message['error'])
                rejected.append(dict(index=len(rows)-1,message=message['error']));pending=False;previous=None;print('state',flush=True);continue
            if not message.get('ready_for_command'):continue
            commands=message.get('available_commands',[])
            if not message.get('in_game'):
                if 'start' in commands and not boot:print('start THE_SILENT 20 '+cfg['display'],flush=True);boot=True
                continue
            g=message['game_state'];sc=g['screen_type'];ss=g['screen_state']
            if g['floor']!=cfg['stats'][3] or sc not in ('GRID','MAP','EVENT'):continue
            if sc=='EVENT' and ss.get('event_id') not in ('The Library','TheLibrary'):continue
            card=lambda c:[c['id'],c['upgrades'],c['uuid']]
            state=dict(screen=sc,commands=commands,options=g.get('choice_list',[]),stats=[g['current_hp'],g['max_hp'],g['gold'],g['floor']],
                       cards=[card(c) for c in ss.get('cards',[])],deck=[card(c) for c in g['deck']],relics=[[q['id'],q['counter']] for q in g['relics']],
                       belt=[[q['id'],q['can_use'],q['can_discard']] for q in g['potions']],
                       selected=[card(c) for c in ss.get('selected_cards',[])],confirm=ss.get('confirm_up'))
            if pending or state==previous:continue
            if len(rows)==len(actions):
                if sc!='MAP':continue
                rows.append(state);return save('settled')
            task=actions[len(rows)]
            if task=='read' or task=='rest':
                if sc!='EVENT' or len(state['options'])!=2:continue
                cmd='choose '+('0' if task=='read' else '1')
            elif task.startswith('pick'):
                if sc!='GRID' or len(state['cards'])!=20 or not (root/'trace').exists():continue
                cmd='choose '+task[4:]
            elif task=='leave':
                if sc!='EVENT' or len(state['options'])!=1:continue
                if 'rest' not in actions and len(state['deck'])!=len(cfg['deck'])+1:continue
                cmd='choose 0'
            elif task.startswith('drop') or task.startswith('use'):
                if sc!='GRID':continue
                cmd='potion '+('discard' if task.startswith('drop') else 'use')+' '+task[-1];pending=task.startswith('use')
            elif task.startswith('reject-'):
                if sc!='GRID':continue
                cmd=task[7:];pending=True
            else:raise ValueError(task)
            rows.append(dict(state,task=task,cmd=cmd));previous=state;save('running');print(cmd,flush=True);expires=time.monotonic()+50
    save('failed','timeout on '+str(actions[len(rows):]))
if __name__=='__main__':run(Path(sys.argv[1]))
