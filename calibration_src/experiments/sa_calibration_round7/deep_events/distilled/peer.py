"""Replay the old simulator's actual decisions on the untouched retail game through the private receiver."""
from pathlib import Path
import json,os,sys,selectors,time
def view(raw):
    g=raw['game_state'];s=g.get('screen_state',{});c=g.get('combat_state',{});pc=c.get('player',{})
    def cards(xs):return [[x['id'],x['uuid'],x['upgrades'],x.get('cost')] for x in xs]
    return dict(screen=g['screen_type'],floor=g['floor'],hp=g['current_hp'],max=g['max_hp'],gold=g['gold'],en=pc.get('energy'),block=pc.get('block'),turn=c.get('turn'),
            event=s.get('event_id'),opts=g.get('choice_list',[]),hand=cards(c.get('hand',[])),shown=cards(s.get('hand',[])),selected=cards(s.get('selected',[])),offers=cards(s.get('cards',[])),
            enemies=[[m['id'],m['current_hp'],m['block']] for m in c.get('monsters',[])],potions=[p['id'] for p in g['potions']],cmds=raw['available_commands'])
def command(a,ui):
    if 0<=a<10:return 'play '+str(a+1)
    if 10<=a<60:return 'play '+str((a-10)%10+1)+' '+str((a-10)//10)
    if 70<=a<75:return 'potion use '+str(a-70)
    if 110<=a<170:return 'key CARD_'+str(a-109) if ui=='HAND_SELECT' else 'choose '+str(a-110)
    if a==177:return 'skip'
    if 105<=a<110:return 'potion discard '+str(a-105)
    if a==170:return 'end'
    if a==171:return 'proceed'
    if a==172:return 'key CONFIRM' if ui=='HAND_SELECT' else 'confirm'
    if a==179:return 'unchoose 0'
    raise ValueError(a)
def main(folder):
    root=Path(folder);cfg=json.loads((root/'inputs').read_text());jobs=cfg['jobs'];branch=cfg['branch'];idx=-1;actions=[];forms=[];sent_form=None;last=None;asked=0;until=time.monotonic()+75;uid={}
    def save(status):
        f=root/'current.tmp';f.write_text(json.dumps(dict(status=status,index=idx,last=last,rows=actions,forced_ui=forms)));f.replace(root/'current')
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();print('ready',flush=True)
    while time.monotonic()<until:
        if time.monotonic()-asked>1:print('state',flush=True);asked=time.monotonic()
        if not rd.select(.1):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,rest=buf.partition(b'\n');buf=bytearray(rest)
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            if idx<0:
                if not r.get('in_game') and 'start' in r['available_commands']:print('start THE_SILENT 20 '+cfg['display'],flush=True);idx=0
                continue
            if not r.get('in_game'):continue
            data=last=view(r);save('running')
            if idx<len(jobs):
                job=jobs[idx];v=job['prior'];a=job['aid'];layout=v.get('layout')
                expected='HAND_SELECT' if layout else {'NEOW_TALK':'EVENT','NEOW_OFFERS':'EVENT','NEOW_CARD_OFFER':'CARD_REWARD','NEOW_CARD_LEAVE':'EVENT','COMBAT_REWARD':'COMBAT_REWARD'}.get(v['page'],{5:'MAP',9:'NONE'}.get(v['floor_type']))
                if v['floor_type']==9 and v['offers'] and not layout:expected='CARD_REWARD'
                if v['page']=='CARD_REWARD':expected='CARD_REWARD'
                if v['page']=='NEOW_POTION_REWARD':expected='COMBAT_REWARD'
                if v['page']=='R7_COMBAT_SINGLE_HAND':expected='HAND_SELECT'
                if v['floor_type']==1:expected='EVENT'
                if v['floor_type']==7:expected='REST'
                if (expected=='MAP' and data['screen']=='REST' and not data['opts'] and 'proceed' in data['cmds']
                        and (data['floor'],data['hp'],data['gold'])==(v['floor'],v['hp'],v['gold']) and sent_form!=idx):
                    forms.append(dict(before_input=idx+1,cmd='proceed',before=data));sent_form=idx;print('proceed',flush=True);continue
                if data['screen']!=expected or (data['floor'],data['hp'],data['gold'])!=(v['floor'],v['hp'],v['gold']):continue
                if data['screen']=='EVENT':
                    if v['page']=='NEOW_TALK' and data['opts']!=['talk'] or v['page']=='NEOW_OFFERS' and len(data['opts'])!=4 or v['page']=='NEOW_CARD_LEAVE' and data['opts']!=['leave']:continue
                if expected=='NONE' and (data['enemies'] and not [m for m in data['enemies'] if m[1]>0]):continue
                if expected=='NONE' and [m[1:3] for m in data['enemies']]!=[[int(m[1]),int(m[3])] for m in v['enemies']]:continue
                if expected=='NONE' and ([c[0] for c in data['hand']]!=v['hand'] or data['en']!=v['energy']):continue
                if expected=='COMBAT_REWARD' and sum(x[0]!=1 for x in v['offers'])!=len(data['opts']) or expected=='MAP' and not data['opts']:continue
                if not layout:uid={}
                if layout:
                    if not uid and not layout['selected']:
                        if [c[0] for c in data['shown']]!=[x[0] for x in layout['remaining']]:continue
                        uid={x[1]:d[1] for x,d in zip(layout['remaining'],data['shown'])}
                    if [c[1] for c in data['selected']]!=[uid.get(k) for _,k in layout['selected']]:continue
                    if [c[1] for c in data['shown']]!=[uid.get(k) for _,k in layout['remaining']]:continue
                cmd=command(a,expected)
            elif idx==len(jobs) and cfg.get('full'):
                if data['screen']!='GAME_OVER' or data['hp']>0:continue
                actions.append(dict(i=idx+1,cmd=None,before=data));save('natural_terminal');return
            elif idx==len(jobs):
                if data['screen']!='CARD_REWARD' or [c[0] for c in data['offers']]!=cfg['offers']:continue
                if branch=='skip' and 'skip' not in data['cmds']:
                    actions.append(dict(i=idx+1,cmd=None,before=data));save('skip_unavailable');return
                cmd='skip' if branch=='skip' else 'choose '+branch
            else:
                if data['screen']!='NONE':continue
                if branch!='skip' and cfg['offers'][int(branch)] not in [c[0] for c in data['hand']]:continue
                actions.append(dict(i=idx+1,cmd=None,before=data));save('settled');return
            if cmd.split()[0] not in data['cmds']:continue
            actions.append(dict(i=idx+1,cmd=cmd,before=data));time.sleep(.28);print(cmd,flush=True);idx+=1;until=time.monotonic()+29;save('running')
    save('unmatched')
if __name__=='__main__':main(sys.argv[1])
