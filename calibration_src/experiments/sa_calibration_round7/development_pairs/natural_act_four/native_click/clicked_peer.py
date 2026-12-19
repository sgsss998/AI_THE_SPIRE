import sys,os,json,time,selectors,re,gzip
from pathlib import Path

def norm(s):return re.sub('[^a-z0-9]','',str(s).lower())
def run(root):
    cfg=json.loads((root/'plan').read_bytes());plan=cfg['plan']
    sys.path.insert(0,cfg['transport'])
    from src.core.action import Action
    sel=selectors.DefaultSelector();sel.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();asked=0
    journal=Path(cfg['journal']) if 'journal' in cfg else None
    rawfile=gzip.open(str(journal)+'.raw.gz','at',compresslevel=3) if journal else None
    def persist(row):
        if journal:
            with journal.open('a') as dst:dst.write(json.dumps(row,separators=(',',':'))+'\n')
    sent=False;last=None;did_boot=True;index=cfg['offset'];history=[];forms=[];deadline=time.monotonic()+90
    def stop(reason,diff=None):
        out=dict(status='settled',finish=reason,inputs=index,rows=history,forms=forms,first_difference=diff)
        if rawfile:rawfile.close()
        p=root/'result.tmp';p.write_text(json.dumps(out));p.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>asked:print('state',flush=True);asked=time.monotonic()+1
        if not sel.select(.2):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):return stop('native command rejected',r['error'])
            if not r.get('ready_for_command'):continue
            if not r.get('in_game'):
                if not did_boot and 'start' in r['available_commands']:print('start THE_SILENT 20 '+cfg['display'],flush=True);did_boot=True
                continue
            game=r['game_state'];ui=game['screen_type'];ss=game['screen_state'];combat=game.get('combat_state',{})
            if int(game['seed'])%(1<<64)!=cfg['seed']:return stop('wrong original seed',game['seed'])
            d=plan[index];card=lambda q:[q['id'],int(q['upgrades'])]
            screen={'EVENT':1,'COMBAT_REWARD':2,'BOSS_REWARD':3,'GRID':4,'MAP':5,'CHEST':6,'REST':7,'SHOP_SCREEN':8,'SHOP_ROOM':8,'NONE':9,'HAND_SELECT':9,'CARD_REWARD':10}.get(ui,0)
            actual=dict(resources=[game[k] for k in ('current_hp','max_hp','gold','floor','act','ascension_level')],page=screen,
                        deck=[card(c) for c in game['deck']],relics=[[norm(q['id']),int(q['counter'])] for q in game['relics']],potions=[norm(q['name']) if q['id']!='Potion Slot' else None for q in game['potions']])
            if combat and ui in ('NONE','HAND_SELECT','GAME_OVER'):
                actual.update(enemies=[[norm(m['id']),m['current_hp'],m['max_hp'],m['block']] for m in combat['monsters']],
                            hand=[card(c) for c in combat['hand']],turn_energy_block=[combat['turn'],combat['player']['energy'],combat['player']['block']])
            if combat and ui in ('NONE','HAND_SELECT') and all(k in combat for k in ('draw_pile','discard_pile','exhaust_pile')):
                actual['pile_counts']=[len(combat[k]) for k in ('draw_pile','discard_pile','exhaust_pile')]
            if ui=='CARD_REWARD':actual['offered_cards']=[card(c) for c in ss.get('cards',[])]
            key=(ui,str(actual),str(game.get('choice_list')),str(ss.get('selected_cards')),str(ss.get('event_id')))
            if sent and key==last:continue
            sent=False;last=key
            diff={k:dict(model=d.get(k),original=v) for k,v in actual.items() if d.get(k)!=v}
            if rawfile:rawfile.write(json.dumps(dict(step=index,source=r),separators=(',',':'))+'\n');rawfile.flush()
            record=dict(step=index,page=ui,menu=game.get('choice_list'),actual=actual)
            if list(diff)==['page'] and d['page']==5 and ui=='EVENT' and game.get('choice_list')==['leave'] and 'choose' in r['available_commands']:
                belt=game.get('potions',[]);mask=set(d['supported'])
                if all(bool(b.get('can_use'))==(70+i in mask) and bool(b.get('can_discard'))==(105+i in mask) for i,b in enumerate(belt)):
                    extra=dict(step=index,ui=ui,event=ss.get('event_id'),native_extra='choose 0',menu=game['choice_list'],resources=actual['resources'])
                    forms.append(extra);persist(extra);sent=True;print('choose 0',flush=True);deadline=time.monotonic()+60;continue
            if (list(diff)==['page'] and ui=='CHEST' and ss.get('chest_open') and ss.get('chest_type')=='BossChest'
                    and d['page']==3 and d.get('action')==171 and 'proceed' in r['available_commands']
                    and set(d['supported'])=={171} and not {'choose','open','return','leave'}&set(r['available_commands'])):
                forms.append(dict(step=index,ui=ui,sim_page=d['page'],command='proceed',native=ss,resources=actual['resources']))
                diff={}
            if ui=='CARD_REWARD' and d.get('pending_original_card_offer') is not None:
                expected=d['pending_original_card_offer'];observed=actual['offered_cards']
                rights=set(d['supported']);expected_rights={110+j for j in range(len(expected))}
                if ss.get('skip_available'):expected_rights.add(177)
                if (expected==observed and rights==expected_rights and set(diff)<= {'page','offered_cards'}
                        and not ss.get('bowl_available') and not d.get('done')):
                    forms.append(dict(step=index,ui=ui,model_page=d['page'],original_offers=observed,
                                      public_actions=sorted(rights),action=d.get('action')))
                    diff={}
                elif expected!=observed:
                    diff['offered_cards']=dict(model=expected,original=observed)
            controls=set(r['available_commands'])-{'key','click','wait','state'}
            same_inventory=all(actual.get(k)==d.get(k) for k in ('deck','relics','potions'))
            om=actual['resources'];sm=d['resources']
            after_live_boss=(om[3] in (50,51,52,56) and sm[3] in (om[3],om[3]+1) and 3<=om[4]<=4 and sm[4] in (om[4],om[4]+1)
                            and om[0]>0 and sm[0]>0 and (om[1],om[2],om[5])==(sm[1],sm[2],sm[5]))
            if (same_inventory and ui=='GAME_OVER' and game.get('room_type')=='TrueVictoryRoom'
                    and bool(ss.get('victory')) and d.get('done') and d.get('won')
                    and om[:3]==sm[:3] and sm[3:]==[56,4,20] and om[3:]==[57,4,20]):
                record.update(terminal='victory',raw=r);history.append(record);return stop('requested original victory matched')
            if (same_inventory and om[0]>0 and sm[0]>0 and (om[1],om[2],om[3],om[4],om[5])==(sm[1],sm[2],52,3,20)
                    and sm[3:6]==[52,4,20] and ui=='EVENT' and ss.get('event_id')=='Spire Heart'
                    and game['room_type']=='VictoryRoom' and controls=={'choose'} and len(game.get('choice_list') or [])==1
                    and len([z for z in ss.get('options',[]) if not z['disabled']])==1
                    and sum(bool(x.get('spire_heart')) for x in forms)<6):
                extra=dict(step=index,spire_heart=True,room=game['room_type'],ui=ui,actual=om,configured_destination=sm,
                           only_option=game['choice_list'][0],options=ss['options'],original_control='choose 0')
                forms.append(extra);persist(extra);sent=True;print('choose 0',flush=True);deadline=time.monotonic()+120;continue
            if (same_inventory and after_live_boss and not game.get('choice_list') and controls in ({'proceed'},{'confirm'})
                    and (game.get('room_phase')=='COMPLETE' or (om[3]==52 and game.get('room_type')=='VictoryRoom' and ui in ('DOOR_UNLOCK','COMPLETE'))) and ui in ('COMPLETE','VICTORY','NONE','MAP','DOOR_UNLOCK','DEATH','BOSS_REWARD')
                    and sum(x.get('step')==index and x.get('intermediate') for x in forms if x.get('intermediate'))<8):
                cmd=next(iter(controls));extra=dict(step=index,intermediate=True,ui=ui,original_control=cmd,
                    original_resources=om,expected_next_resources=sm,actual_room=game['room_type'])
                forms.append(extra);persist(extra);sent=True;print(cmd,flush=True);deadline=time.monotonic()+120;continue
            if diff:
                record['raw']=r;history.append(record);return stop('first difference',diff)
            if 'action' not in d:history.append(record);return stop('requested prefix matched')
            a=d['action'];cmd=Action.from_id(a).to_command()
            if ui=='HAND_SELECT' and 110<=a<120:cmd='key CARD_'+str(a-109)
            if ui=='HAND_SELECT' and a==172:cmd='key CONFIRM'
            if cmd.split()[0] not in r['available_commands']:
                record['raw']=r;history.append(record);return stop('original action missing',dict(action=a,command=cmd,available=r['available_commands']))
            record.update(action=a,command=cmd);history.append(record);persist(record);index+=1;sent=True;print(cmd,flush=True);deadline=time.monotonic()+60
    return stop('original did not reach the next stable decision',dict(last=last))
if __name__=='__main__':run(Path(sys.argv[1]))
