"""Read true command boundaries, target states and an independent original per-action timeline."""
import json,os,selectors,sys,time
from pathlib import Path
def run(root):
    cfg=json.loads((root/'plan').read_bytes());poll=selectors.DefaultSelector();poll.register(sys.stdin,selectors.EVENT_READ)
    buf=b'';rows=[];active=None;boot=False;asked=0;cutoff=time.monotonic()+115
    def finish(status):
        timeline=root/'timeline'
        try:observed=[json.loads(x) for x in timeline.read_text().splitlines()] if timeline.exists() else []
        except ValueError:observed=[]
        dest=root/'result.tmp';dest.write_text(json.dumps(dict(status=status,rows=rows,timeline=observed)));dest.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<cutoff:
        if time.monotonic()>asked:print('state',flush=True);asked=time.monotonic()+.6
        if not poll.select(.1):continue
        chunk=os.read(sys.stdin.fileno(),65536)
        if not chunk:return finish('source_ended')
        buf+=chunk
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):return finish('rejected')
            if not r.get('ready_for_command'):continue
            if not r.get('in_game'):
                if not boot and 'start' in r['available_commands']:boot=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if not (root/'ready').is_file():continue
            g=r['game_state'];ss=g['screen_state'];c=g.get('combat_state');rights=r['available_commands']
            if g['screen_type']=='COMBAT_REWARD' and len(rows)==len(cfg['commands']):
                rows.append(dict(rewards=ss['rewards'],hp=g['current_hp'],gold=g['gold'],rights=rights));return finish('settled')
            if not c:continue
            selecting=(g['screen_type']=='HAND_SELECT')
            if len(rows)==1 and (not selecting or ss['selected'] or 'choose' not in rights):continue
            if len(rows)==2 and (not selecting or not ss['selected'] or 'confirm' not in rights):continue
            if len(rows)==3 and (selecting or c['turn']<=cfg['turn']):continue
            if not selecting and 'end' not in rights:continue
            def pile(k):return [[j['id'],j['upgrades'],j['uuid'],j.get('is_playable')] for j in c.get(k,[])]
            p=c['player'];hand=pile('hand')
            if not rows and ([k[0] for k in hand]!=[k[0] for k in cfg['piles'][0]] or c['turn']!=cfg['turn']):continue
            if rows and any(m['current_hp']==0 and m['powers'] for m in c['monsters']):continue
            state=dict(hp=g['current_hp'],maximum=g['max_hp'],gold=g['gold'],floor=g['floor'],act=g['act'],turn=c['turn'],block=p['block'],energy=p['energy'],
                powers={k['id']:k['amount'] for k in p['powers']},actors=[dict(id=m['id'],hp=m['current_hp'],maximum=m['max_hp'],block=m['block'],gone=m['is_gone'],
                intent=m['intent'],powers={k['id']:k['amount'] for k in m['powers']}) for m in c['monsters']],held=[[k['id'],k['counter']] for k in g['relics']],
                hand=hand,draw=pile('draw_pile'),discard=pile('discard_pile'),exhaust=pile('exhaust_pile'),rights=rights)
            if (root/'timeline').exists():
                try:state['hidden']=json.loads((root/'timeline').read_text().splitlines()[-1])
                except (ValueError,IndexError):continue
            if not state.get('hidden'):continue
            state['wire']=dict(available_commands=rights,game_state=dict(screen_type=g['screen_type'],
                screen_state=ss,potions=g['potions'],combat_state=dict(hand=c['hand'],monsters=c['monsters'])))
            if len(rows)==len(cfg['commands']):rows.append(state);return finish('settled')
            cmd=cfg['commands'][len(rows)]
            rows.append(dict(state,command=cmd));finish('running');print(cmd,flush=True);cutoff=time.monotonic()+70
    finish('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
