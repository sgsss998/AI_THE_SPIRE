"""Drive original split, Dagger Throw+, individual selects, reselect/undo pointer and Confirm."""
from pathlib import Path
import json,os,selectors,sys,time

def run(root):
    cfg=json.loads((root/'plan').read_bytes())
    poll=0;buf=bytearray();started=False;split=None;settling=False;rows=[];errors=[];observed=None
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ)
    def save(status,reason=None):
        t=root/'res.tmp'
        t.write_text(json.dumps(dict(status=status,reason=reason,split=split,rows=rows,errors=errors,last=observed)))
        t.replace(root/'result')
    print('ready',flush=True)
    until=time.monotonic()+100
    while time.monotonic()<until:
        if time.monotonic()>poll:
            print('state',flush=True);poll=time.monotonic()+.65
        if not rd.select(.15):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):
                if not settling:return save('failed',r['error'])
                errors.append(dict(at=len(rows)-1,error=r['error']));settling=False
                print('state',flush=True);continue
            if not r.get('ready_for_command') or settling:continue
            rights=r['available_commands']
            if not r.get('in_game'):
                if not started and 'start' in rights:
                    started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            g=r['game_state'];c=g.get('combat_state') or {};actors=c.get('monsters',[]);u=g['screen_state']
            obs=[{k:a.get(k) for k in ('id','current_hp','max_hp','block','intent','move_id','move_adjusted_damage','is_gone','powers')} for a in actors]
            if split is None and len(actors)==1 and actors[0]['current_hp']==61 and 'end' in rights:
                split=dict(parent=obs);print('end',flush=True);continue
            if split and 'children' not in split and len(actors)==3 and 'play' in rights:
                split['children']=obs;(root/'restore').write_text('before play');print('state',flush=True);continue
            if not (root/'object').exists() or len(actors)!=3:continue
            obj=json.loads((root/'object').read_bytes());ui=g['screen_type']
            if not rows and (ui!='NONE' or 'play' not in rights or actors[0]['current_hp']!=51 or c['player']['energy']!=2):continue
            if ui!=obj['screen']:continue
            if [x['uuid'] for x in c['hand']]!=[x[2] for x in obj['hand']]:continue
            if ui=='HAND_SELECT' and [x['uuid'] for x in u['selected']]!=[x[2] for x in obj['selected']]:continue
            observed=dict(objects=obj,screen=ui,rights=rights,options=g.get('choice_list'),actors=obs,stats=[g['current_hp'],g['max_hp'],g['gold']],
                energy=c['player']['energy'],turn=c['turn'],player_powers=c['player']['powers'],belt=[[q['id'],q['can_use'],q['can_discard']] for q in g['potions']],
                relics=[[q['id'],q['counter']] for q in g['relics']],select_flags={k:v for k,v in u.items() if k not in ('selected','hand')})
            sent=[z['label'] for z in rows]
            if sent and ui=='NONE' and sent[-1]!='confirm':continue
            if sent and 'confirm' not in sent:
                if ui!='HAND_SELECT' or 'choose' not in rights and not obj['selected']:continue
                if sent[-1]=='play' and (len(obj['hand'])!=4 or obj['selected']):continue
                if sent[-1].startswith(('pick','replace')) and [x[3] for x in obj['selected']]!=[int(sent[-1].split()[1])]:continue
                if sent[-1]=='undo' and obj['selected']:continue
            if sent and sent[-1]=='confirm':
                if ui!='NONE' or 'end' not in rights or len(obj['hand'])!=3 or len(obj['discard'])!=len(cfg['all_piles'][1])+2:continue
            if len(rows)==len(cfg['ops']):
                rows.append(observed);return save('settled')
            label=cfg['ops'][len(rows)];args=label.split();op=args[0];pointer=False
            if op=='play':cmd='play 2 0'
            elif op in ('pick','replace'):
                where=next(j for j,x in enumerate(obj['hand']) if x[3]==int(args[1]))
                cmd=('choose ' if op=='pick' else 'replace ')+str(where);pointer=op=='replace'
            elif op=='undo':cmd='undo';pointer=True
            elif op=='invalidcancel':cmd='cancel';settling=True
            elif op=='invalidconfirm':cmd='confirm';settling=True
            elif op=='confirm':cmd='confirm'
            else:raise ValueError(label)
            rows.append(dict(observed,label=label,command=cmd));save('running')
            if pointer:
                tmp=root/'click.tmp';tmp.write_text(cmd);tmp.replace(root/'pick')
            else:print(cmd,flush=True)
            until=time.monotonic()+38
    save('failed','timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
