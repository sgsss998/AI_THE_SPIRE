"""Use actual retail card plays and store both living targets and spent corpses by physical position."""
import json,os,sys,selectors,time
from pathlib import Path
def run(root):
    cfg=json.loads((root/'plan').read_bytes());stream=selectors.DefaultSelector();stream.register(sys.stdin,selectors.EVENT_READ)
    buf=b'';rows=[];last=None;sent=None;boot=False;asked=0;deadline=time.monotonic()+100
    def save(status):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last)));tmp.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>asked:print('state',flush=True);asked=time.monotonic()+.8
        if not stream.select(.1):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):return save('input-error')
            if not r.get('ready_for_command'):continue
            if not r.get('in_game'):
                if not boot and 'start' in r['available_commands']:boot=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if not (root/'loot_ready').is_file():continue
            g=r['game_state'];c=g.get('combat_state');rights=r['available_commands']
            if g.get('screen_type')=='COMBAT_REWARD' and 'choose' in rights and len(rows)==len(cfg['commands']):
                offer=g['screen_state']['rewards']
                if any(v['reward_type']=='CARD' for v in offer):
                    last=dict(rewards=offer,hp=g['current_hp'],gold=g['gold'],floor=g['floor'],rights=rights,phase=g['room_phase'])
                    rows.append(last);save('running');print('choose '+str(next(i for i,v in enumerate(offer) if v['reward_type']=='CARD')),flush=True);continue
            if g.get('screen_type')=='CARD_REWARD' and len(rows)==len(cfg['commands'])+1:
                ss=g['screen_state'];rows.append(dict(cards=[[k['id'],k['upgrades']] for k in ss['cards']],skip=ss.get('skip_available'),rights=rights))
                return save('settled')
            if not c or 'end' not in rights:continue
            pile=lambda k:[[j['id'],j['upgrades'],j['uuid']] for j in c.get(k,[])]
            last=dict(player_powers={q['id']:q['amount'] for q in c['player']['powers']},actors=[dict(name=m['id'],hp=m['current_hp'],max=m['max_hp'],block=m['block'],gone=m['is_gone'],
                powers={q['id']:q['amount'] for q in m['powers']}) for m in c['monsters']],hand=pile('hand'),draw=pile('draw_pile'),
                discard=pile('discard_pile'),exhaust=pile('exhaust_pile'),hp=g['current_hp'],maximum=g['max_hp'],gold=g['gold'],energy=c['player']['energy'],
                block=c['player']['block'],turn=c['turn'],held=[[h['id'],h['counter']] for h in g['relics']],rights=rights)
            if not rows:
                if [h[0] for h in last['hand']]!=[h[0] for h in cfg['piles'][0]] or last['energy']!=cfg['energy']:continue
            elif sent in [h[2] for h in last['hand']]:continue
            if cfg.get('settled',True) and rows and any(m['gone'] and m['powers'] and cfg['actors'][k]['hp']>0 for k,m in enumerate(last['actors'])):continue
            if len(rows)>=len(cfg['commands']):continue
            j=len(rows);cmd=cfg['commands'][j];pos=int(cmd.split()[1])-1;sent=last['hand'][pos][2]
            rows.append(dict(last,cmd=cmd,card=last['hand'][pos]));save('running');print(cmd,flush=True);deadline=time.monotonic()+45
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
