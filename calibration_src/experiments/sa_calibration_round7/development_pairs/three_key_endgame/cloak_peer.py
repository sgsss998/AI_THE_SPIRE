"""Issue the recorded actions; stop on the first mismatching state rather than steering the original to a target."""
import os,sys,json,time,selectors
from pathlib import Path

def run(root):
    cfg=json.loads((root/'native-plan').read_text());rows=[];last=None;started=False;poll=0;buf=bytearray()
    stream=selectors.DefaultSelector();stream.register(sys.stdin,selectors.EVENT_READ)
    steps=cfg['rows'];until=time.monotonic()+110
    def done(reason):
        f=root/'result.tmp';f.write_text(json.dumps(dict(status='settled',reason=reason,rows=rows)));f.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<until:
        if time.monotonic()-poll>.8:print('state',flush=True);poll=time.monotonic()
        if not stream.select(.15):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:msg=json.loads(line)
            except ValueError:continue
            if msg.get('error'):return done(dict(original_error=msg['error'],index=len(rows)))
            if not msg.get('ready_for_command'):continue
            cmds=msg.get('available_commands',[])
            if not msg.get('in_game'):
                if not started and 'start' in cmds:started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            g=msg['game_state'];c=g.get('combat_state') or {};ss=g['screen_state'];m=c.get('monsters') or []
            if g['floor']!=51 or not (root/'uuid-map').exists():continue
            ids=json.loads((root/'uuid-map').read_text());ui=g['screen_type']
            if ui not in ('HAND_SELECT','NONE','GAME_OVER'):continue
            if not m and ui!='GAME_OVER':continue
            if ui=='NONE' and 'end' not in cmds:continue
            hand=ss.get('hand',[]) if ui=='HAND_SELECT' else c.get('hand',[])
            selected=ss.get('selected',[]) if ui=='HAND_SELECT' else []
            physical=lambda items:[ids.get(x['uuid'],-1) for x in items]
            if not rows and (not hand or any(v<0 for v in physical(hand))):continue
            state=dict(ui=ui,hand=physical(hand),selected=physical(selected),hp=g['current_hp'],gold=g['gold'],
                       energy=c.get('player',{}).get('energy'),block=c.get('player',{}).get('block'),
                       monsters=[[x['id'],x['current_hp'],x['block'],x['intent'],x.get('move_adjusted_damage'),x.get('move_hits'),x['powers']] for x in m],
                       relics=[[r['id'],r['counter']] for r in g['relics']],powers=c.get('player',{}).get('powers',[]))
            if state==last:continue
            expected=steps[len(rows)];op=expected['command']
            diff={}
            if op:
                for name,value in (('hand',expected['visible']),('selected',expected['selected']),('hp',expected['hp']),('gold',expected['gold']),
                                   ('block',expected['resources'][0]),('energy',expected['resources'][1])):
                    if name in ('hand','selected'):
                        objects=hand if name=='hand' else selected
                        faces=[[x['id'],x['upgrades']] for x in objects]
                        face_key='visible_faces' if name=='hand' else 'selected_faces'
                        if faces!=expected[face_key] or any(j>=0 and j!=k for j,k in zip(state[name],value)):
                            diff[name]=[{'faces':expected[face_key],'ids':value},{'faces':faces,'ids':state[name]}]
                    elif state[name]!=value:diff[name]=[value,state[name]]
                expected_monsters=[[x['hp'],x['block']] for x in expected['monsters']]
                got=[[x[1],x[2]] for x in state['monsters']]
                if expected_monsters!=got:diff['monster_hp_block']=[expected_monsters,got]
            else:
                if state['hp']!=0 and expected['done']:diff['death']=[0,state['hp']]
            record=dict(index=len(rows),action=expected['action'],snapshot=msg,physical=state,diff=diff);rows.append(record)
            if diff:return done('first substantive difference')
            if op is None:return done('recorded terminal')
            if op.split()[0] not in cmds:return done(dict(unavailable_command=op,available=cmds))
            record['issued']=op;last=state;until=time.monotonic()+40;print(op,flush=True)
    done(dict(timeout_at=len(rows),last_command=rows[-1].get('issued') if rows else None))
if __name__=='__main__':run(Path(sys.argv[1]))
