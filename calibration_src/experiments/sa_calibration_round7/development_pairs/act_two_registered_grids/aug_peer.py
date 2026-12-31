"""Send actual native grid commands by original permanent UUID and track RNG on every observed step."""
import json,os,sys,selectors,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'plan').read_bytes());script=cfg['script'];rows=[];previous=None;boot=False;asked=0
    stream=selectors.DefaultSelector();stream.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();deadline=time.monotonic()+100
    def save(status):
        tmp=root/'snapshot.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows)));tmp.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>asked:print('state',flush=True);asked=time.monotonic()+1
        if not stream.select(.2):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            if not r.get('in_game'):
                if not boot and 'start' in r['available_commands']:print('start THE_SILENT 20 '+cfg['display'],flush=True);boot=True
                continue
            g=r['game_state'];ss=g['screen_state'];page=g['screen_type']
            if g['floor']!=cfg['stats'][3] or page not in ('EVENT','GRID','MAP') or not (root/'trace').exists():continue
            card=lambda x:[x['id'],x['upgrades'],x['uuid']]
            row=dict(screen=page,stats=[g['current_hp'],g['max_hp'],g['gold'],g['floor']],commands=r['available_commands'],choices=g['choice_list'],
                     deck=[card(x) for x in g['deck']],shown=[card(x) for x in ss.get('cards',[])],selected=[card(x) for x in ss.get('selected_cards',[])],
                     relics=[[x['id'],x['counter']] for x in g['relics']],belt=[[x['id'],x['can_use'],x['can_discard']] for x in g['potions']],
                     rng=list(map(int,(root/'trace').read_text().split(','))),confirm=ss.get('confirm_up'),cancel=ss.get('can_cancel'))
            if row==previous:continue
            if len(rows)==len(script):
                if page!='MAP':continue
                rows.append(row);return save('settled')
            op=script[len(rows)]
            if op=='open':
                if page!='EVENT' or ss.get('event_id')!='Drug Dealer' or len(row['choices'])!=3:continue
                cmd='choose 1'
            elif op=='leave':
                if page!='EVENT' or row['choices']!=['leave'] or len(row['deck'])!=len(cfg['deck']):continue
                cmd='choose 0'
            elif op.startswith('slot'):
                if page!='GRID' or len(row['shown'])!=len(cfg['deck'])-1:continue
                target=rows[0]['deck'][int(op[4:])][2];idx=[n for n,c in enumerate(row['shown']) if c[2]==target]
                if len(idx)!=1:raise ValueError((op,idx))
                cmd='choose '+str(idx[0])
            else:raise ValueError(op)
            rows.append(dict(row,task=op,cmd=cmd));previous=row;save('running');print(cmd,flush=True);deadline=time.monotonic()+45
    save('failed')
if __name__=='__main__':run(Path(sys.argv[1]))
