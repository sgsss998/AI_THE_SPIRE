"""Use the ordinary original game's own reward and potion buttons."""
import json,os,selectors,sys,time
from pathlib import Path
def run(root):
    cfg=json.loads((root/'plan').read_bytes())
    script=cfg['script'];rows=[];previous=None;next_query=0;buffer=b'';grant_frames=[]
    selector=selectors.DefaultSelector();selector.register(sys.stdin,selectors.EVENT_READ)
    def save(status):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,potion_grant_frames=grant_frames)));tmp.replace(root/'result')
    print('ready',flush=True);deadline=time.monotonic()+100
    while time.monotonic()<deadline:
        if time.monotonic()>=next_query:
            print('state',flush=True);next_query=time.monotonic()+1
        if not selector.select(.15):continue
        buffer+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:source=json.loads(line)
            except ValueError:continue
            if source.get('error'):return save('original rejected: '+source['error'])
            if not source.get('in_game') or not source.get('ready_for_command'):continue
            g=source['game_state'];sc=g['screen_state'];ui=g['screen_type'];rights=source['available_commands']
            if g['floor']!=20 or g['seed']!=cfg['seed']:continue
            state=dict(screen=ui,stats=[g[k] for k in ('current_hp','max_hp','gold','floor','act')],belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']],
                rewards=sc.get('rewards',[]),cards=[[c['id'],c['upgrades'],c['uuid']] for c in sc.get('cards',[])],
                deck=[[c['id'],c['upgrades'],c['uuid']] for c in g['deck']],relics=[[r['id'],r['counter']] for r in g['relics']],commands=rights)
            if ui=='MAP':state['next_x']=sorted(n['x'] for n in sc['next_nodes'])
            if state==previous:continue
            if rows and rows[-1]['op']=='drink' and any(p[0]=='Potion Slot' for p in state['belt']):
                if not grant_frames or state['belt']!=grant_frames[-1]:grant_frames.append(state['belt'])
                continue
            if len(rows)==len(script):
                if ui!='MAP':continue
                rows.append(state);return save('matched')
            op=script[len(rows)];types=[r['reward_type'] for r in state['rewards']]
            if op in ('gold','take','open'):
                target={'gold':'GOLD','take':'POTION','open':'CARD'}[op]
                if ui!='COMBAT_REWARD' or target not in types:continue
                if op=='take' and state['rewards'][types.index(target)]['potion']['id']!='EntropicBrew':return save('different original potion')
                cmd='choose '+str(types.index(target))
            elif op in ('drink','discard'):
                if state['belt'][0]!=['EntropicBrew',True,True]:continue
                cmd='potion '+('use' if op=='drink' else 'discard')+' 0'
            elif op in ('back','claim_first','claim_last'):
                if ui!='CARD_REWARD' or len(state['cards'])!=4:continue
                cmd={'back':'skip','claim_first':'choose 0','claim_last':'choose 3'}[op]
            else:
                if ui!='COMBAT_REWARD':continue
                cmd='proceed'
            if cmd.split()[0] not in rights:return save('missing original control: '+cmd)
            rows.append(dict(state,op=op,sent=cmd));previous=state
            print(cmd,flush=True);deadline=time.monotonic()+45
    save('timed out')
if __name__=='__main__':run(Path(sys.argv[1]))
