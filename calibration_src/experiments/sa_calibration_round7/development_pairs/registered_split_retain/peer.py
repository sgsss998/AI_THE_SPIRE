"""Replay real player inputs from the living Boss, including the actual retained corpse positions."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'plan').read_text());poll=selectors.DefaultSelector();poll.register(sys.stdin,selectors.EVENT_READ)
    buf=b'';rows=[];before=None;boot=False;asked=0;cutoff=time.monotonic()+160
    def save(status,last=None):
        timeline=root/'timeline';trace=[]
        if timeline.exists():
            for ln in timeline.read_text().splitlines():
                try:trace.append(json.loads(ln))
                except ValueError:continue
        dest=root/'result.tmp';dest.write_text(json.dumps(dict(status=status,rows=rows,last=last,timeline=trace)));dest.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<cutoff:
        if time.monotonic()-asked>.6:print('state',flush=True);asked=time.monotonic()
        if not poll.select(.1):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            l,_,buf=buf.partition(b'\n')
            try:r=json.loads(l)
            except ValueError:continue
            if r.get('error'):save('rejected',r['error']);return
            if not r.get('ready_for_command'):continue
            rights=r['available_commands']
            if not r.get('in_game'):
                if not boot and 'start' in rights:boot=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if not (root/'ready').exists() or not (root/'timeline').exists():continue
            g=r['game_state'];s=g['screen_state'];cb=g.get('combat_state')
            if cb is None:continue
            def pile(k):return [(c['id'],c['upgrades'],c['uuid'],c.get('cost'),c.get('is_playable')) for c in cb.get(k,[])]
            p=cb['player'];turn=cb['turn'];n=len(rows);actors=cb['monsters']
            if not rows and (turn!=cfg['turn'] or [x[0] for x in pile('hand')]!=[x[0] for x in cfg['piles'][0]] or [x['id'] for x in actors]!=['SlimeBoss']):continue
            key=(turn,g['screen_type'],p['energy'],tuple((a['id'],a['current_hp'],a['is_gone']) for a in actors),tuple(x[2] for x in pile('hand')),
                 tuple(x['uuid'] for x in s.get('selected',[])),tuple(x['uuid'] for x in s.get('hand',[])),p['block'])
            if key==before:continue
            text=(root/'timeline').read_text().splitlines()
            try:obs=json.loads(text[-1])
            except (ValueError,IndexError):continue
            if [(a['id'],a['current_hp']) for a in actors]!=[(a['id'],a['hp']) for a in obs['actors']]:continue
            if n==len(cfg['commands']):
                if len(actors)!=5 or g['screen_type'] not in ('NONE','HAND_SELECT'):continue
            else:
                cmd=cfg['commands'][n];kind=cmd.split()[0]
                if kind=='end' or kind=='play':
                    if 'end' not in rights or g['screen_type']!='NONE' or kind not in rights:continue
                elif g['screen_type']!='HAND_SELECT' or kind not in rights:continue
            state=dict(screen=g['screen_type'],menu=s,rights=rights,hidden=obs,hp=g['current_hp'],maximum=g['max_hp'],gold=g['gold'],floor=g['floor'],act=g['act'],turn=turn,block=p['block'],energy=p['energy'],
                powers={k['id']:k['amount'] for k in p['powers']},held=[[x['id'],x['counter']] for x in g['relics']],belt=[x['id'] for x in g['potions']],
                actors=actors,hand=pile('hand'),draw=pile('draw_pile'),discard=pile('discard_pile'),exhaust=pile('exhaust_pile'),wire=dict(available_commands=rights,game_state=dict(screen_type=g['screen_type'],screen_state=s,potions=g['potions'],combat_state=dict(hand=cb['hand'],monsters=actors))))
            if n==len(cfg['commands']):rows.append(state);save('settled');return
            rows.append(dict(state,command=cmd));before=key;save('running');print(cmd,flush=True);cutoff=time.monotonic()+75
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
