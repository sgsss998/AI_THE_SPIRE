"""Use original event controls and resolve every native card choice by its permanent UUID."""
import json,os,selectors,sys,time
from pathlib import Path
def run(root):
    cfg=json.loads((root/'plan').read_bytes());script=cfg['script'];rows=[];prior=None;boot=False;asked=0;last=None;denied=[]
    stream=selectors.DefaultSelector();stream.register(sys.stdin,selectors.EVENT_READ);buf=b'';deadline=time.monotonic()+110
    def save(status):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last,denied=denied)));tmp.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>asked:print('state',flush=True);asked=time.monotonic()+.9
        if not stream.select(.1):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):
                if not rows or not rows[-1]['op'].startswith('deny_'):return save('unexpected-error')
                denied.append([rows[-1]['op'],r['error']]);prior=None;print('state',flush=True);continue
            if not r.get('ready_for_command'):continue
            rights=r['available_commands']
            if not r.get('in_game'):
                if not boot and 'start' in rights:boot=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            g=r['game_state'];ss=g['screen_state'];ui=g['screen_type']
            if g['floor']!=cfg['stats'][3] or ui not in ('EVENT','GRID','MAP') or not (root/'trace').exists():continue
            if ui=='EVENT' and ss.get('event_id')!=cfg['id']:continue
            words=(root/'trace').read_text().split(',')
            if ui in ('GRID','MAP') and words[4]!=ui:continue
            if ui=='GRID' and (len(words)!=12 or bool(int(words[9]))!=bool(ss.get('confirm_up'))):continue
            cards=lambda items:[[c['id'],c['upgrades'],c['uuid']] for c in items]
            deck=cards(g['deck']);shown=cards(ss.get('cards',[]));selected=cards(ss.get('selected_cards',[]))
            last=dict(ui=ui,rights=rights,options=g.get('choice_list',[]),deck=deck,shown=shown,selected=selected,
                keys=list(map(int,words[5:8])),preview_uuid=words[8] if ui=='GRID' and int(words[9]) else None,stats=[g['current_hp'],g['max_hp'],g['gold'],g['floor'],g['act']],held=[[x['id'],x['counter']] for x in g['relics']],
                belt=[[x['id'],x['can_use'],x['can_discard']] for x in g['potions']],confirm=ss.get('confirm_up'),cancel=bool(int(words[10])) if ui=='GRID' else None,
                purge=bool(int(words[11])) if ui=='GRID' else None,rng=list(map(int,words[:3])),event_id=ss.get('event_id'))
            if last==prior:continue
            if len(rows)==len(script):
                if ui!='MAP':continue
                rows.append(last);return save('settled')
            op=script[len(rows)]
            if op in ('pay','continue','leave','skip','heal'):
                if ui!='EVENT' or 'choose' not in rights:continue
                j=({'pay':0,'skip':1} if cfg['id']=='Beggar' else {'pay':1,'skip':2,'heal':0}).get(op,0)
                if op in ('continue','leave') and len(last['options'])!=1:continue
                if op in ('pay','skip','heal') and j>=len(last['options']):continue
                cmd='choose '+str(j)
            elif op in ('drop0','deny_use'):
                if op=='drop0' and not last['belt'][0][2]:return save('missing-potion')
                cmd='potion discard 0' if op=='drop0' else 'potion use 0'
            elif ui!='GRID':continue
            elif op.startswith('physical'):
                if last['confirm'] or 'choose' not in rights:continue
                uuid=rows[0]['deck'][int(op[8:])][2];idx=[k for k,c in enumerate(shown) if c[2]==uuid]
                if len(idx)!=1:return save('wrong-native-identity')
                cmd='choose '+str(idx[0])
            elif op=='undo':
                if not last['confirm'] or 'key' not in rights:continue
                cmd='key CANCEL'
            elif op=='confirm':
                if not last['confirm'] or 'confirm' not in rights:continue
                cmd='confirm'
            elif op.startswith('deny_'):
                if last['confirm'] or not shown:continue
                cmd={'deny_cancel':'cancel','deny_confirm':'confirm','deny_past_end':'choose '+str(len(shown))}[op]
            else:return save('unknown-script-op')
            rows.append(dict(last,op=op,cmd=cmd));prior=last;save('running');print(cmd,flush=True);deadline=time.monotonic()+48
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
