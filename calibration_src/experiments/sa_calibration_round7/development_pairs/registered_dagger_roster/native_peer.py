"""Capture each ready original command boundary, including an action's discard prompt."""
import json,os,selectors,sys,time
from pathlib import Path

def main(root):
    cfg=json.loads((root/'plan').read_bytes())
    poll=selectors.DefaultSelector();poll.register(sys.stdin,selectors.EVENT_READ)
    buf=b'';rows=[];started=False;asked=0;previous=None;limit=time.monotonic()+130
    def finish(status):
        t=root/'timeline'
        events=[json.loads(line) for line in t.read_text().splitlines()] if t.exists() else []
        file=root/'result.partial';file.write_text(json.dumps(dict(status=status,rows=rows,timeline=events)))
        file.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<limit:
        if time.monotonic()>asked:print('state',flush=True);asked=time.monotonic()+.45
        if not poll.select(.1):continue
        data=os.read(sys.stdin.fileno(),65536)
        if not data:return finish('source_ended')
        buf+=data
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):return finish('rejected')
            if not r.get('ready_for_command'):continue
            if not r.get('in_game'):
                if not started and 'start' in r['available_commands']:
                    started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if not (root/'ready').exists():continue
            g=r['game_state'];c=g.get('combat_state');p=g['screen_type'];rights=r['available_commands']
            if not c:continue
            state=c['player']; hand=c['hand'];turn=c['turn']
            if not rows and (len(hand)!=4 or turn!=cfg['turn'] or 'end' not in rights):continue
            pile=lambda name:[[card['id'],card['upgrades'],card['uuid'],card.get('is_playable'),card.get('has_target')] for card in c.get(name,[])]
            sample=dict(page=p,turn=turn,hp=g['current_hp'],maximum=g['max_hp'],gold=g['gold'],energy=state['energy'],block=state['block'],
                        actors=c['monsters'],hand=pile('hand'),draw=pile('draw_pile'),discard=pile('discard_pile'),exhaust=pile('exhaust_pile'),
                        potions=g['potions'],rights=rights,choices=g.get('choice_list',[]),screen_state=g['screen_state'])
            prev=previous
            if prev:
                cmd,old=prev
                if cmd=='end' and turn<=old['turn']:continue
                if cmd.startswith('play ') and p==old['page'] and old['hand'][int(cmd.split()[1])-1][2] in {card['uuid'] for card in hand}:continue
                if cmd.startswith('choose ') and p==old['page'] and old['screen_state']==sample['screen_state'] and old['choices']==sample['choices']:continue
                if cmd=='confirm' and p==old['page']:continue
            if p not in ('NONE','HAND_SELECT','COMBAT_REWARD') and not 'play' in rights:continue
            if p=='NONE' and not ('end' in rights or 'play' in rights):continue
            try:sample['hidden']=json.loads((root/'timeline').read_text().splitlines()[-1])
            except (FileNotFoundError,IndexError,ValueError):continue
            if prev and sample['hidden']['turn']!=turn:continue
            if len(rows)==len(cfg['commands']):
                rows.append(sample);return finish('settled')
            cmd=cfg['commands'][len(rows)]
            if cmd.split()[0] not in rights:continue
            rows.append(dict(sample,command=cmd));previous=(cmd,sample);finish('running')
            print(cmd,flush=True);limit=time.monotonic()+60
    finish('timeout')
if __name__=='__main__':main(Path(sys.argv[1]))
