import json
from .plan import edition,campaign,step
from ...combined_hand_and_sear import native_compare
from ....background_native.adjudicate import bind_native


def event_confirmation(g,expected,old):
    ss=g['screen_state'];same=old and old['raw']['game_state'].get('screen_state',{}).get('event_id')==ss.get('event_id')
    return bool(same and g['screen_type']=='EVENT' and ss.get('event_id') in ('Golden Wing','Mushrooms','Golden Idol') and
        expected['global_screen']==5 and g['floor']==expected['floor'] and [p['label'] for p in ss['options'] if not p['disabled']]==['Leave']
        and g.get('choice_list')==['leave'])


def respond(exchange,plan,stop):
    from .. import capture
    job=plan['job'];rng=job['process_rng'];engine=edition.make_engine(process_words=rng['initial_words'],purchase_sound=rng['shop_pitch'])
    ss=edition.make_session(engine);f=ss.reset(job['seed']);idx=0;prior=None;positions=[];old=None
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        for j in range(len(plan['rows'])+16):
            req=exchange/f'request-{j}'
            while not req.exists():
                if stop.wait(.03):return
            msg=json.loads(req.read_bytes());snap=msg['snapshot'];raw=snap['raw'];g=raw['game_state'];ops=msg['commands']
            if prior is not None and prior['kind']=='registered':
                f=step(ss,f,plan['rows'][idx]['action']);idx+=1
            key=snap['session'],snap['sequence'];out=exchange.parent
            launch=json.loads((out/'START_INPUT.json').read_bytes())['launch_id']
            bind_native([dict(before=snap,after=snap)],{key:snap},list((out/'native_oracle').rglob('native_oracle.jsonl')),launch)
            expected=plan['rows'][idx]['before'] if idx<len(plan['rows']) else plan['rows'][-1]['after']
            actual=dict(floor=g['floor'],hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],deck=[[c['id'],c['upgrades']] for c in g['deck']],
                        belt=[p['id'] for p in g['potions']],held=[r['id'] for r in g['relics']])
            different={k:dict(model=expected[k],original=v) for k,v in actual.items() if v!=expected[k]}
            if different:answer=dict(status='first_original_difference',fields=different)
            elif idx>=len(plan['rows']):answer=dict(status='model_route_ended_without_native_terminal')
            elif event_confirmation(g,expected,old):answer=dict(aid=110,kind='presentation',reason=g['screen_state']['event_id']+' sole Leave after registered choice')
            else:
                a=plan['rows'][idx]['action'];matches=[]
                mapped=snap
                if g['screen_type']=='SHOP_SCREEN' and 'choice_list' not in g and 'choose' not in raw['available_commands']:
                    mapped=dict(snap,raw=dict(raw,game_state=dict(g,choice_list=[])))
                for n,cmd in ops:
                    if cmd=='key CANCEL' and n==173 and g['screen_type']=='GRID' and g['screen_state'].get('for_upgrade') and g['screen_state'].get('confirm_up'):
                        api=173 if f.page=='PERMANENT_CARD_PREVIEW' and f.supported_actions[173] else None
                    elif cmd.startswith('r7hand '):
                        api=n if g['screen_type']=='HAND_SELECT' and f.supported_actions[n] else None
                    else:
                        r=dict(index=idx+1,aid=n,before=mapped,command=cmd,legal=msg['legal'],wire_type='communication_command')
                        try:api,_=native_compare.original_action(r,f,engine)
                        except (AssertionError,KeyError,ValueError,IndexError):continue
                    if api==a:matches.append(n)
                if len(matches)==1:answer=dict(aid=matches[0],kind='registered',reason='registered development policy action')
                else:answer=dict(status='unbound_original_control',pending=a,choices=g.get('choice_list'),screen=g['screen_type'],candidates=ops)
            if 'status' in answer:answer.update(matched_model=idx,inputs=j)
            else:
                pos=dict(native_index=j+1,model_before=idx,**answer,command=dict(ops)[answer['aid']],packet=snap['raw_hash'])
                positions.append(pos);prior=pos;old=snap
                capture.campaign.write(out/'ALIGNMENT.json',positions)
            dest=exchange/f'response-{j}';tmp=dest.with_suffix('.partial');tmp.write_text(json.dumps(answer));tmp.replace(dest)
            if 'status' in answer:return
