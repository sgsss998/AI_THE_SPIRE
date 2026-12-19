"""Collect one original Silent A20 run after freeze, with a blank seed and no OS controls."""
from __future__ import annotations
from pathlib import Path
import hashlib,importlib.util,json,os,selectors,sys,time,uuid
from hand_wire import encode,verified,hand_receipt,use_grid_cancel_key,grid_cancel_evidence


def record(path,data):
    with path.open('a') as out:
        out.write(json.dumps(data,separators=(',',':'))+'\n')
        out.flush();os.fsync(out.fileno())


def native_tools(config):
    snapshot=Path(config['snapshot']);sys.path.insert(0,str(snapshot))
    from src.core.action import Action
    from src.core.action_rules import legal_action_ids
    from src.core.live_transport import decision_hash,effect_witness,is_ready_observation
    policy_path=Path(config['original_policy'])
    assert hashlib.sha256(policy_path.read_bytes()).hexdigest()==config['policy_sha256']
    spec=importlib.util.spec_from_file_location('native_r3_policy',policy_path)
    policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)
    return Action,legal_action_ids,decision_hash,effect_witness,is_ready_observation,policy.choose


def _five(snapshot,previous,tools):
    action_type,legal_action_ids,_,_,_,choose=tools
    raw=snapshot['raw'];game=raw['game_state'];view=game['screen_state'];ui=game['screen_type']
    if ui=='HAND_SELECT' and 'selection_actions' not in view:
        rights=raw['available_commands'];rows=view['hand'];selected=view['selected']
        maximum=view['max_cards']
        if type(maximum) is not int or maximum<0 or len(rows)>10:raise ValueError('Unbound original hand row')
        legal=([110+i for i in range(len(rows))] if 'choose' in rights and len(selected)<maximum else [])
        if 'confirm' in rights and (selected or view.get('can_pick_zero')):legal.append(172)
    else:legal=legal_action_ids(raw)
    if not legal:raise ValueError('No known native action')
    previous_ui=previous['before']['raw']['game_state']['screen_type'] if previous else ''
    if previous_ui=='SHOP_SCREEN' and previous['aid']==178 and ui=='SHOP_ROOM' and 171 in legal:
        aid,reason=171,'leave the already visited shop'
    elif previous_ui=='CARD_REWARD' and previous['aid']==177 and ui=='COMBAT_REWARD' and 171 in legal:
        other=[110+j for j,x in enumerate(view['rewards']) if x['reward_type'] not in ('CARD','SAPPHIRE_KEY') and 110+j in legal]
        aid,reason=(other[0] if other else 171),'collect a remaining reward or leave'
    else:aid,reason=choose(game,action_type,legal)
    assert aid in legal
    action=action_type.from_id(aid);key=None
    if ui=='HAND_SELECT' and (110<=aid<120 or aid==172):
        if aid==172:proof={'type':'confirm'}
        else:
            j=aid-110;c=view['hand'][j];proof=dict(type='choose',choice_index=j,object_id=c['id'],object_uuid=c['uuid'])
        key=encode(snapshot,aid,proof);cmd=key.command
    elif use_grid_cancel_key(aid,raw):
        cmd='key CANCEL'
    else:cmd=action.to_command()
    if cmd.split()[0] not in raw['available_commands']:raise ValueError('Unavailable native command')
    return aid,cmd,key,action,legal,reason


def select_action(snapshot,previous,tools):
    from native_menu import select
    return select(snapshot,previous,tools,_five)

def main(root):
    cfg=json.loads((root/'instructions.json').read_text());out=Path(cfg['output'])
    cursor=None
    if cfg.get('original_cursor_controls'):
        from cursor_controls import CursorObserver, operation, verifies
        cursor=CursorObserver(out/'native_oracle')
    settlement=None
    tools=native_tools(cfg);started=False;seed=None;pending=None;previous=None;seq=0;index=0;recent=[];session=str(uuid.uuid4())
    incoming=selectors.DefaultSelector();incoming.register(sys.stdin,selectors.EVENT_READ);buf=bytearray()
    def issue(cmd):
        record(out/'wire.jsonl',dict(at=time.time(),sequence=seq,index=index,command=cmd));print(cmd,flush=True)
    def finish(status,**kw):
        temp=out/'PEER_RESULT.partial'
        temp.write_text(json.dumps(dict(status=status,seed=seed,actions=index,**kw),indent=2)+'\n')
        temp.replace(out/'PEER_RESULT.json')
    issue('ready');deadline=time.monotonic()+100;query=time.monotonic()+.5
    try:
        while time.monotonic()<deadline:
            if time.monotonic()>=query:issue('state');query=time.monotonic()+6
            if not incoming.select(.15):continue
            chunk=os.read(sys.stdin.fileno(),65536)
            if not chunk:finish('protocol_closed');return
            buf.extend(chunk)
            while b'\n' in buf:
                line,_,rest=buf.partition(b'\n');buf=bytearray(rest)
                try:raw=json.loads(line)
                except (UnicodeDecodeError,ValueError):continue
                seq+=1
                raw_hash=hashlib.sha256(json.dumps(raw,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
                record(out/'packets.jsonl',dict(session=session,sequence=seq,at=time.time(),raw_hash=raw_hash,raw=raw))
                if not tools[4](raw):continue
                if not started:
                    if raw.get('in_game') or 'start' not in raw.get('available_commands',()):continue
                    started=True;issue('start THE_SILENT 20'+(' '+cfg['dev_display'] if 'dev_display' in cfg else ''));query=time.monotonic()+6;continue
                if not raw.get('in_game'):continue
                g=raw['game_state'];ui=g['screen_type']
                if seed is None:
                    seed=g['seed'];assert type(seed) is int and (g['class'],g['ascension_level'])==('THE_SILENT',20)
                    (out/'SEED.json').write_text(json.dumps(dict(seed=seed,seed_argument=cfg.get('dev_display'),at=time.time())))
                    if 'dev_seed' in cfg and seed!=cfg['dev_seed']:raise ValueError('Historical seed disagrees')
                    if 'dev_seed' not in cfg and seed%(1<<64) in cfg['prior_seeds']:finish('historical_seed_collision');return
                if int(g['seed'])!=seed:raise ValueError('Unexpected run changed')
                if ui!='GAME_OVER' and (g['current_hp']<=0 or (ui=='NONE' and g.get('combat_state') and not any(m['current_hp']>0 and not m['is_gone'] for m in g['combat_state']['monsters']))):continue
                snapshot=dict(raw=raw,session=session,sequence=seq,raw_hash=raw_hash,decision_hash=tools[2](raw))
                if pending:
                    before,aid,cmd,key,action,legal,reason=pending;witness=tools[3](action,before['raw'],raw)
                    receipt=hand_receipt(before,key,snapshot) if key else None
                    if key and receipt is None:continue
                    cancel_wire,grid_receipt=grid_cancel_evidence(before,snapshot) if cmd=='key CANCEL' else (None,None)
                    if cmd=='key CANCEL' and grid_receipt is None:continue
                    if not witness and not key and grid_receipt is None:continue
                    if cursor is not None and ui=='NONE':
                        captured=cursor.read(snapshot)
                        if settlement is None:
                            command=operation(raw,captured)
                            if command:
                                settlement=(snapshot,captured,command)
                                issue(command);query=time.monotonic()+1
                                continue
                        else:
                            intermediate,pre,command=settlement
                            if intermediate['raw']['game_state']!=raw['game_state']:
                                raise ValueError('Original cursor operation changed the game state')
                            if not verifies(command,intermediate,snapshot,pre,captured):
                                continue
                    elif settlement is not None:
                        raise ValueError('Original cursor operation changed the screen')
                    index+=1;previous=dict(index=index,aid=aid,command=cmd,before=before,after=snapshot,witness=witness,hand_receipt=receipt,reason=reason,legal=legal,
                                        wire_type='private_hand_key' if key else 'communication_command',
                                        model_free_decision=True)
                    if settlement is not None:
                        intermediate,_,command=settlement
                        previous['cursor_settlement']=dict(command=command,before=intermediate)
                        settlement=None
                    if grid_receipt is not None:
                        previous.update(wire_type=cancel_wire,grid_receipt=grid_receipt)
                    record(out/'ACTIONS.jsonl',previous);pending=None
                if ui=='GAME_OVER':
                    finish('natural_terminal',terminal=snapshot);return
                aid,cmd,key,act,legal,reason=select_action(snapshot,previous,tools)
                ident=(snapshot['decision_hash'],aid)
                if ident in recent and ui not in ('NONE','HAND_SELECT') and (ui,aid)!=('SHOP_SCREEN',178):raise ValueError('Repeated native decision')
                recent=(recent+[ident])[-6:];pending=(snapshot,aid,cmd,key,act,legal,reason)
                time.sleep(.2);issue(cmd);query=time.monotonic()+6;deadline=time.monotonic()+100
        finish('unconfirmed_native_input',pending=pending[2] if pending else None)
    except Exception as e:finish('unsupported_or_error',cause=repr(e));raise
if __name__=='__main__':main(Path(sys.argv[1]))
