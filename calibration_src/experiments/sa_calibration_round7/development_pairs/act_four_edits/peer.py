"""Select a named physical card and living target in the real client, and retain every stable receipt."""
import json,os,sys,time,selectors
from pathlib import Path
def choose(mode,rows,msg):
    g=msg['game_state'];c=g.get('combat_state') or {};ss=g['screen_state'];ui=g['screen_type']
    if ui in ('COMBAT_REWARD','GAME_OVER','COMPLETE','VICTORY'):return None
    if ui=='HAND_SELECT':
        if ss['selected'] or not ss['hand']:return 'confirm'
        return 'choose '+str(next((i for i,x in enumerate(ss['hand']) if x['id']=='AscendersBane'),0))
    if ui!='NONE' or 'end' not in msg['available_commands']:return False
    names=[r['id'] for r in c['monsters']];alive=[j for j,x in enumerate(c['monsters']) if x['current_hp']>0 and not x['is_gone']]
    hand=c['hand'];issued=[r['command'] for r in rows]
    def card(name,target=None):
        slot=next((i for i,k in enumerate(hand) if k['id']==name and k['is_playable']),None)
        if slot is None:return None
        return 'play '+str(slot+1)+((' '+str(target)) if target is not None else '')
    if mode=='heart-victory':
        if not alive:return None
        if c['turn']>1 and card('Wraith Form v2'):return card('Wraith Form v2')
        return (card('Adrenaline') or card('Deadly Poison',0) or card('Catalyst',0) or 'end')
    if not rows:
        target=1 if mode.startswith('shield-right') else 0
        return card('RitualDagger',target)
    if mode in ('shield-pass','shield-right-pass') or mode=='heart-fragile':return 'end'
    if mode.startswith('shield'):
        if len(alive)!=1:return False
        if mode=='shield-clock' and len(rows)==1:return '@wait'
        if len(rows)==1 or (mode=='shield-clock' and len(rows)==2):return card('Survivor') or 'end'
        return card('RitualDagger',alive[0]) or 'end'
    if len(rows)==1:return card('RitualDagger',0)
    return (card('Neutralize',0) or card('Strike_G',0) or card('Defend_G') or 'end')
def run(root):
    cfg=json.loads((root/'config').read_text());rows=[];last=None;started=False;poll=0;buf=bytearray()
    stream=selectors.DefaultSelector();stream.register(sys.stdin,selectors.EVENT_READ);until=time.monotonic()+130
    def finish(reason):
        p=root/'tempresult';trace=root/'collection-trace';p.write_text(json.dumps(dict(status='settled',reason=reason,rows=rows,collection_trace=[json.loads(s) for s in trace.read_text().splitlines()] if trace.exists() else [])));p.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<until:
        if time.monotonic()-poll>1:print('state',flush=True);poll=time.monotonic()
        if not stream.select(.16):continue
        buf.extend(os.read(0,65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:z=json.loads(line)
            except ValueError:continue
            if z.get('error'):return finish({'error':z['error']})
            if not z.get('ready_for_command'):continue
            cmds=z['available_commands']
            if not z.get('in_game'):
                if 'start' in cmds and not started:started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            g=z['game_state']
            if g['act']!=4 or (g['floor']!=cfg['floor'] and not (cfg.get('finish_victory') and g['floor']==cfg['floor']+1)):continue
            c=g.get('combat_state') or {};ss=g['screen_state']
            if not rows and (not c or len(c['hand'])!=min(7,len(cfg['deck'])) or g['current_hp']!=cfg['hp']):continue
            state=(g['floor'],g['screen_type'],ss,g['current_hp'],c)
            if state==last:continue
            op=choose(cfg['scenario'],rows,z)
            if cfg.get('finish_victory') and g['screen_type']!='GAME_OVER' and not c:
                if 'proceed' in cmds:op='proceed'
                elif 'confirm' in cmds:op='confirm'
                elif 'choose' in cmds and g['choice_list']:op='choose 0'
                else:continue
            if op is False:continue
            if op is None and g['screen_type'] not in ('COMBAT_REWARD','GAME_OVER','COMPLETE','VICTORY') and not (cfg['scenario']=='heart-victory' and all(m['current_hp']==0 for m in c['monsters'])):return finish({'missing_selected_card':len(rows),'snapshot':z})
            rows.append(dict(index=len(rows),command=op,snapshot=z))
            if op is None:return finish('victory' if cfg['scenario']=='heart-victory' and g['current_hp']>0 else ('terminal' if g['screen_type']=='GAME_OVER' else 'reward'))
            if op=='@wait':
                last=state;continue
            if op.split()[0] not in cmds:return finish({'unavailable':op,'available':cmds})
            if len(rows)>110:return finish('excessive length')
            last=state;until=time.monotonic()+40;print(op,flush=True)
    finish({'timeout':len(rows)})
if __name__=='__main__':run(Path(sys.argv[1]))
