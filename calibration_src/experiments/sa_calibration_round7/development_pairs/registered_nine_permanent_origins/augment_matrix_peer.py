"""Click real event controls. Record every selectable native UUID and optional confirm step."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'plan').read_text());rows=[];last=None;started=False;asked=0;buf=bytearray()
    selectors_=selectors.DefaultSelector();selectors_.register(sys.stdin,selectors.EVENT_READ)
    def trace():
        p=root/'transforms'
        return [q for line in p.read_text().splitlines() if line.strip() for q in (json.loads(line),) if q['uses_misc_rng']] if p.exists() else []
    def save(status):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last,trace=trace(),matrix=(root/'matrix').read_text().splitlines() if status=='settled' else [])));tmp.replace(root/'result')
    script=['option']
    if len(cfg['pos'])==2:script+=['first','first','first']
    if cfg['discard'] is not None:script+=['discard']
    script+=['second' if len(cfg['pos'])==2 else 'first']
    def data(raw):
        g=raw['game_state'];s=g.get('screen_state',{});deck=g['deck'];ids=[x['uuid'] for x in deck]
        return dict(screen=g['screen_type'],event=s.get('event_id'),commands=raw['available_commands'],options=g.get('choice_list',[]),
                    deck=[[x['uuid'],x['id'],x['upgrades']] for x in deck],shown=[ids.index(x['uuid']) for x in s.get('cards',[])],
                    selected=[ids.index(x['uuid']) for x in s.get('selected_cards',[])],num=s.get('num_cards'),confirm=s.get('confirm_up'),cancel=s.get('can_cancel'),
                    belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']],relics=[[r['id'],r['counter']] for r in g['relics']],
                    hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],floor=g['floor'],keys=g.get('keys'))
    print('ready',flush=True);deadline=time.monotonic()+150
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1:
            print('state',flush=True);asked=time.monotonic()
        if not selectors_.select(.1):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:raw=json.loads(line)
            except ValueError:continue
            if not raw.get('ready_for_command'):continue
            if not raw.get('in_game'):
                if not started and 'start' in raw['available_commands']:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            if raw['game_state']['floor']!=cfg['stats'][3]:continue
            now=data(raw);last=now
            if rows and now==rows[-1]['state']:continue
            save('running');i=len(rows)
            if i==len(script):
                if now['screen']=='GRID' and now['confirm'] and 'confirm' in now['commands']:
                    script.extend(['undo','first','confirm'])
                else:
                    expected='Drug Dealer' if len(cfg['pos'])==2 else 'Transmorgrifier'
                    if now['screen']!='EVENT' or now['options']!=['leave'] or len(now['deck'])!=cfg['final_size'] or now['deck']==rows[0]['state']['deck'] or len(trace())!=len(cfg['pos'])*2:continue
                    rows.append(dict(state=now));rows=[dict(**x['state'],**{k:v for k,v in x.items() if k!='state'}) for x in rows];save('settled');return
            op=script[i]
            if op=='option':
                if now['screen']!='EVENT' or 'choose' not in now['commands'] or len(now['options'])<2:continue
                cmd='choose '+str(cfg['option'])
            elif op=='confirm':
                if not now['confirm'] or 'confirm' not in now['commands']:continue
                cmd='confirm'
            elif op=='undo':
                if not now['confirm'] or 'key' not in now['commands']:continue
                cmd='key CANCEL'
            elif op=='discard':
                if now['screen']!='GRID' or not now['belt'][cfg['discard']][2]:continue
                cmd='potion discard '+str(cfg['discard'])
            else:
                if now['screen']!='GRID' or now['confirm'] or 'choose' not in now['commands']:continue
                pos=cfg['pos'][int(op=='second')]
                if len(cfg['pos'])==2:
                    want=[cfg['pos'][0]] if (op=='second' or i==2) else []
                    if now['selected']!=want:continue
                cmd='choose '+str(now['shown'].index(pos))
            rows.append(dict(state=now,input=op,sent=cmd));save('running');print(cmd,flush=True)
            deadline=time.monotonic()+90
    save('incomplete')
if __name__=='__main__':run(Path(sys.argv[1]))
