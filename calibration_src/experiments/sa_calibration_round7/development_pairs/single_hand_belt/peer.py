"""Issue actual original commands, including target and hand coordinates, and bind each packet to the settled objects."""
import os,sys,json,time,selectors
from pathlib import Path


def run(root):
    cfg=json.loads((root/'plan').read_text());rows=[];last=None;old=None;started=False;poll=0;buffer=bytearray()
    stream=selectors.DefaultSelector();stream.register(sys.stdin,selectors.EVENT_READ)
    def save(stage):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=stage,rows=rows,last=last)));tmp.replace(root/'result')
    print('ready',flush=True)
    while True:
        if time.monotonic()-poll>.6:print('state',flush=True);poll=time.monotonic()
        if not stream.select(.12):continue
        buffer.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:msg=json.loads(line)
            except ValueError:continue
            cmds=msg.get('available_commands',[])
            if not msg.get('ready_for_command'):continue
            if not msg.get('in_game'):
                if not started and 'start' in cmds:print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            g=msg['game_state'];view=g['screen_state'];c=g.get('combat_state') or {}
            wp=root/'witness'
            if g['floor']!=3 or not wp.is_file():continue
            w=json.loads(wp.read_bytes());ui=g['screen_type']
            if w['ui']!=ui or w['belt']!=[p['id'] for p in g['potions']]:continue
            if ui=='HAND_SELECT' and ([x['uuid'] for x in view.get('selected',[])]!=[x[0] for x in w['selected']] or
                [x['uuid'] for x in view.get('hand',[])]!=[x[0] for x in w['hand']]):continue
            if w==old:continue
            pots=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']]
            last=dict(screen=ui,commands=cmds,belt=pots,object_state=w)
            save('running')
            target=cfg['script'][len(rows)];op=target.split()[0];cmd=None
            if op=='play':
                if ui!='NONE' or 'play' not in cmds or [r[1] for r in w['hand']]!=[r[0] for r in cfg['hand_before']]:continue
                cmd=target
            elif op in ('potion','choose','confirm','undo'):
                if ui!='HAND_SELECT' or (op!='undo' and op not in cmds):continue
                if op=='potion' and (not pots[0][1 if 'use' in target else 2] or pots[0][0]=='Potion Slot'):continue
                if op=='confirm' and len(w['selected'])!=1:continue
                if op=='undo' and (len(w['selected'])!=1 or 'key' not in cmds):continue
                cmd='key CANCEL' if op=='undo' else target
            elif op=='end':
                if ui!='NONE' or 'end' not in cmds or w['turn']!=1:continue
                if cfg['use'] and cfg['seed']==4000064 and w['powers'].get('Strength')!=5:continue
                if cfg['use'] and cfg['seed']==6000029 and w['enemies'][cfg['target']]['powers'].get('Poison')!=6:continue
                cmd='end'
            elif op=='stop':
                if ui!='NONE' or 'end' not in cmds or w['turn']!=2:continue
                rows.append(last);save('settled');return
            if not cmd:continue
            rows.append(dict(last,command=cmd));old=w;save('running');print(cmd,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]))
