"""Collect the original menu after a lethal Strike and a Power Potion."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    plan=json.loads((root/'plan').read_bytes())
    sel=selectors.DefaultSelector();sel.register(sys.stdin,selectors.EVENT_READ)
    pending=bytearray();rows=[];started=False;ask=0
    def save(status,last):
        temp=root/'result.tmp'
        temp.write_text(json.dumps(dict(status=status,rows=rows,last=last)))
        temp.replace(root/'result')
    print('ready',flush=True);until=time.monotonic()+110
    while time.monotonic()<until:
        if time.monotonic()-ask>.6:print('state',flush=True);ask=time.monotonic()
        if not sel.select(.15):continue
        pending.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in pending:
            line,_,pending=pending.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):save('failed',q['error']);return
            if not q.get('ready_for_command'):continue
            rights=q['available_commands']
            if not q.get('in_game'):
                if not started and 'start' in rights:print('start THE_SILENT 20 '+plan['display'],flush=True);started=True
                continue
            g=q['game_state'];c=g.get('combat_state') or {}
            actors=c.get('monsters',[])
            if len(actors)!=2:continue
            hp=[m['current_hp'] for m in actors];hand=c['hand'];ui=g['screen_type'];belt=[z['id'] for z in g['potions']]
            view=dict(screen=ui,hp=hp,hand=[(x['id'],x['uuid'],x['cost']) for x in hand],belt=belt,options=g.get('choice_list',[]),
                offered=[(x['id'],x['uuid']) for x in g['screen_state'].get('cards',[])],controls=rights)
            if not rows:
                if 'play' not in rights or hp!=[4,33] or [x['id'] for x in hand]!=['Strike_G','Defend_G'] or belt[0]!='PowerPotion':continue
                cmd='play 1 0'
            elif len(rows)==1:
                if 'potion' not in rights or hp!=[0,33] or ui!='NONE':continue
                cmd='potion use 0'
            elif len(rows)==2:
                if ui!='CARD_REWARD' or 'choose' not in rights:continue
                assert [r[0] for r in view['offered']]==plan['offers']
                cmd='skip' if plan['pick']==3 else 'choose '+str(plan['pick'])
                if cmd.split()[0] not in rights:save('wrong_control',view);return
            else:
                if ui!='NONE' or 'end' not in rights or hp!=[0,33]:continue
                expected=['Defend_G']+([] if plan['pick']==3 else [plan['offers'][plan['pick']]])
                if sorted(x['id'] for x in hand)!=sorted(expected):continue
                rows.append(view);save('settled',None);return
            rows.append(dict(view,command=cmd));save('running',None);print(cmd,flush=True)
    save('timeout',None)
if __name__=='__main__':run(Path(sys.argv[1]))
