"""Use original screen choices, observe individual reward objects, then proceed to the second-act map."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'plan').read_bytes());started=False;rows=[];last=None;stage='boss';cursor=0;last_claim=None;attempted=False
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=b'';poll=0
    def save(status,error=None):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=status,error=error,rows=rows,last=last)));tmp.replace(root/'result')
    print('ready',flush=True);until=time.monotonic()+90
    while time.monotonic()<until:
        if time.monotonic()>poll:print('state',flush=True);poll=time.monotonic()+.8
        if not rd.select(.1):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):return save('failed',r['error'])
            if not r.get('ready_for_command'):continue
            rights=r['available_commands']
            if not r.get('in_game'):
                if not started and 'start' in rights:started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if not (root/'objects').exists():continue
            g=r['game_state'];ui=g['screen_type'];ss=g['screen_state'];obj=json.loads((root/'objects').read_bytes())
            if obj['act']!=g['act'] or (ui in ('GRID','COMBAT_REWARD','BOSS_REWARD') and ui!=obj['screen']):continue
            if [x[:2] for x in obj['owned']]!=[[x['id'],x['counter']] for x in g['relics']]:continue
            native_shelf=[x['id'] for x in ss.get('relics',[])] if ui=='BOSS_REWARD' else [x['relic']['id'] for x in ss.get('rewards',[]) if x['reward_type']=='RELIC'] if ui=='COMBAT_REWARD' else []
            if ui in ('BOSS_REWARD','COMBAT_REWARD') and native_shelf!=[x[0] for x in obj['shelf']]:continue
            last=dict(screen=ui,act=g['act'],floor=g['floor'],stats=[g['current_hp'],g['max_hp'],g['gold']],rights=rights,choices=g.get('choice_list',[]),
                owned=obj['owned'],shelf=obj['shelf'],keys=obj['keys'],pools=obj['pools'],deck=[[x['id'],x['upgrades'],x['uuid']] for x in g['deck']],
                belt=[[x['id'],x['can_use'],x['can_discard']] for x in g['potions']],grid=[[x['id'],x['upgrades'],x['uuid']] for x in ss.get('cards',[])],
                confirm=ss.get('confirm_up'),cancel=ss.get('cancel_up'),tip=obj.get('dismiss'))
            if stage=='boss':
                if ui!='BOSS_REWARD' or 'choose' not in rights:continue
                names=[x[0] for x in obj['shelf']]
                if names.count('Calling Bell')!=1:return save('failed',('boss inventory differs',names))
                cmd='choose '+str(names.index('Calling Bell'));label='bell';stage='curse'
            elif stage=='curse':
                if ui!='GRID' or not ss.get('confirm_up') or 'confirm' not in rights:continue
                if [x[0] for x in last['grid']]!=['CurseOfTheBell']:return save('failed','different confirm')
                cmd='confirm';label='curse';stage='gifts'
            elif stage=='tip':
                hit=last['tip']
                if 'click' not in rights or not hit or obj['screen']!='FTUE':continue
                cmd=f'click left {hit[0]} {hit[1]} 1';label='dismiss warning';stage='gifts'
            elif stage=='gifts':
                if ui!='COMBAT_REWARD':continue
                items=[x[0] for x in obj['shelf']]
                if last_claim and (last_claim in items or last_claim not in [x[0] for x in obj['owned']]):continue
                if not attempted and cfg['warn']:
                    if 'proceed' not in rights:continue
                    attempted=True;cmd='proceed';label='first leave';stage='tip'
                elif cursor<len(cfg['order']):
                    index=cfg['order'][cursor]
                    if not cursor:original_items=items.copy()
                    wanted=original_items[index]
                    if wanted not in items:return save('failed',('missing claim',wanted))
                    cmd='choose '+str(items.index(wanted));label='take '+wanted;cursor+=1;last_claim=wanted
                else:
                    if 'proceed' not in rights:continue
                    cmd='proceed';label='leave gifts';stage='next'
            else:
                if ui=='MAP' and g['act']==2:
                    rows.append(last);return save('settled')
                if ui not in ('CHEST','NONE') or 'proceed' not in rights or rows[-1]['label']=='enter city':continue
                cmd='proceed';label='enter city'
            rows.append(dict(last,label=label,cmd=cmd));save('running');print(cmd,flush=True);until=time.monotonic()+45
    save('failed','timeout '+stage)
if __name__=='__main__':run(Path(sys.argv[1]))
