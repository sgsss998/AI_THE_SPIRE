"""Only replay the historical R6 retail run. Stop at the first divergence; do not start another run."""
from pathlib import Path
import hashlib,json,os,re,selectors,sys,time
if __package__:
    from .hand_wire import encode,verified
else:
    from hand_wire import encode,verified

FIELDS=('seed','class','ascension_level','act','act_boss','floor','current_hp','max_hp','gold','deck','potions','relics','choice_list','screen_type','screen_state','room_phase','room_type','combat_state','map')
DECOR={'uuid','name','body_text','event_name','last_update','capture_alignment'}

def clean(value):
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items() if k not in DECOR}
    if isinstance(value,list):return [clean(v) for v in value]
    return value

def project(raw):
    game=raw['game_state'];out={k:clean(game[k]) for k in FIELDS if k in game}
    if game['screen_type']=='SHOP_SCREEN' and game.get('choice_list') in (None, []):
        shop=game['screen_state']
        fees=[item['price'] for kind in ('cards','relics','potions') for item in shop[kind]]
        if shop['purge_available']:
            fees.append(shop['purge_cost'])
        if 'choose' not in raw['available_commands'] and all(price>game['gold'] for price in fees):
            out['choice_list']=[]
    if 'combat_state' in out:
        # CM's ordinary card-list API reports the draw pile without guaranteed physical order.
        c=out['combat_state'];c['draw_pile']=sorted(c['draw_pile'],key=lambda v:json.dumps(v,sort_keys=True))
    return out

def diff(a,b):
    return {k:dict(expected=a.get(k),observed=b.get(k)) for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)}

def split_cache_difference(expected,observed):
    # The dead, gone Fungi Beast can no longer attack, target or revive.
    # Keep its raw intent damage in the evidence while comparing all other fields.
    stale=[]
    if 'combat_state' not in expected or 'combat_state' not in observed:return diff(expected,observed),stale
    copy=dict(observed)
    copy['combat_state']=c=dict(observed['combat_state'])
    c['monsters']=list(c['monsters'])
    for i,(a,b) in enumerate(zip(expected['combat_state']['monsters'],c['monsters'])):
        if all(v['id']=='FungiBeast' and v['current_hp']==0 and v['is_gone'] and not v['half_dead'] for v in (a,b)):
            key='move_adjusted_damage'
            if a.get(key)!=b.get(key):
                stale.append(dict(slot=i,monster=b['id'],key=key,expected=a.get(key),observed=b.get(key)))
                c['monsters'][i]=dict(b,**{key:a.get(key)})
    return diff(expected,copy),stale


def fresh_snapshot(raw,seq):
    return dict(raw=raw,session='private-r6-development-replay',sequence=seq,
        decision_hash=hashlib.sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest())

def observed_packet(snapshot, launch, index):
    raw=snapshot['raw']
    digest=hashlib.sha256(json.dumps(raw,ensure_ascii=False,sort_keys=True,separators=(',',':'),
        allow_nan=False).encode()).hexdigest()
    return dict(raw=raw,session=launch,sequence=snapshot['sequence'],index=index,raw_hash=digest)

def main(dest):
    root=Path(dest);cfg=json.loads((root/'instructions.json').read_text())
    steps=cfg['journal'];seed=cfg['seed'];phase=-1;seq=0;last=None;sent=None;key=None;records=[];diffs={};latest=None;extra_sent=False;extras=[];cache_diffs=[]
    cursor=None;pending_cursor=None
    if cfg.get('release_original_cursor'):
        if __package__:
            from . import cursor_controls
        else:
            import cursor_controls
        cursor=cursor_controls.CursorObserver(root/'native')
    pipe=selectors.DefaultSelector();pipe.register(sys.stdin,selectors.EVENT_READ);buf=bytearray()
    def wire(cmd):
        print(cmd,flush=True)
        with (root/'commands.jsonl').open('a') as f:f.write(json.dumps(dict(phase=phase,command=cmd,time=round(time.monotonic(),3)))+'\n')
    def save(status):
        out=dict(status=status,seed=seed,verified_steps=len(records),records=records,first_difference=diffs,phase=phase,current=latest,incidental_controls=extras,nonacting_corpse_display=cache_diffs)
        temp=root/'progress.partial';temp.write_text(json.dumps(out,sort_keys=True));temp.replace(root/'progress.json')
    wire('ready');query=time.monotonic()+.5;deadline=time.monotonic()+55
    while True:
        now=time.monotonic()
        if now>deadline:
            save('first_difference' if diffs else 'no_next_state');return
        if now>=query:
            wire('state');query=now+6
        if not pipe.select(.15):continue
        chunk=os.read(sys.stdin.fileno(),65536)
        if not chunk:save('closed');return
        buf.extend(chunk)
        while b'\n' in buf:
            line,_,rest=buf.partition(b'\n');buf=bytearray(rest)
            try:raw=json.loads(line)
            except (ValueError,UnicodeDecodeError):continue
            tiny=raw.get('game_state',{})
            with (root/'packets.jsonl').open('a') as fn:
                fn.write(json.dumps(dict(phase=phase,time=round(time.monotonic(),3),ready=raw.get('ready_for_command'),screen=tiny.get('screen_type'),choice=tiny.get('choice_list'),available=raw.get('available_commands'),error=raw.get('error')))+'\n')
            if not raw.get('ready_for_command'):continue
            seq+=1
            if phase<0:
                if 'start' not in raw['available_commands'] or raw.get('in_game') is not False:continue
                assert cfg['display_seed'] and re.fullmatch(r'[0-9A-Z]+',cfg['display_seed'])
                wire('start THE_SILENT 20 '+cfg['display_seed']);phase=0;deadline=time.monotonic()+45;continue
            if not raw.get('in_game') or 'game_state' not in raw:continue
            now_time=time.monotonic();view=project(raw)
            latest={k:view.get(k) for k in ('seed','act','floor','current_hp','gold','screen_type')}
            assert int(view['seed'])==seed
            expected=steps[phase-1]['after'] if sent is not None else steps[0]['before']
            diffs,stale=split_cache_difference(expected,view)
            if diffs:
                if sent is not None and not extra_sent and steps[phase-1]['incidental'] and raw['game_state']['screen_type']=='NONE':
                    evt,=steps[phase-1]['incidental'];b=last['raw']['game_state'];c=raw['game_state']['combat_state']
                    chosen=b['screen_state']['hand'][evt['hand_slot']]
                    slots=[i for i,card in enumerate(c['hand']) if card['uuid']==chosen['uuid'] and card['id']==evt['card'] and card['is_playable']]
                    target=c['monsters'][evt['target_index']]
                    if len(slots)==1 and target['id']==evt['monster'] and not target['is_gone'] and target['current_hp']>0 and verified(last,key,fresh_snapshot(raw,seq)):
                        extra_cmd=f"play {slots[0]+1} {evt['target_index']}"
                        extra_sent=True;extras.append(dict(index=phase,command=extra_cmd,**evt))
                        wire(extra_cmd)
                continue
            current=fresh_snapshot(raw,seq)
            if sent is not None and key and not verified(last,key,current):
                diffs={'hand_instance':'physical card did not reach expected native destination'};continue
            if cursor is not None and view['screen_type']=='NONE' and view.get('combat_state'):
                status=cursor.read(current)
                if pending_cursor:
                    command,initial,initial_status=pending_cursor
                    if not cursor_controls.verifies(command,initial,current,initial_status,status):
                        diffs={'cursor':'Original cursor release is not witnessed at the same decision'};continue
                    if status['independent_legal_actions']['boundary']['admissible'] is not True:
                        query=min(query,now_time+.25)
                        continue
                    with (root/'cursor_receipts.jsonl').open('a') as output:
                        output.write(json.dumps(dict(index=phase+1,command=command,
                            before=observed_packet(initial,root.name,phase+1),
                            after=observed_packet(current,root.name,phase+1)),separators=(',',':'))+'\n')
                    pending_cursor=None
                elif command:=cursor_controls.operation(raw,status):
                    pending_cursor=(command,current,status)
                    wire(command);query=now_time+.5;deadline=now_time+25
                    continue
            if stale:cache_diffs.append(dict(index=phase,phase='after',details=stale))
            if sent is not None:
                records.append(dict(index=phase,command=sent,screen=view['screen_type'],floor=view['floor'],hp=view['current_hp'],compared=len(view),
                                    selected_uuid=key.expected_uuid if key else None))
            if phase==len(steps):
                assert view['screen_type']=='GAME_OVER'
                save('natural_end');return
            row=steps[phase];prior_delta,prior_stale=split_cache_difference(row['before'],view)
            if prior_stale:cache_diffs.append(dict(index=phase+1,phase='before',details=prior_stale))
            if prior_delta:
                diffs=prior_delta;save('archived_boundary_differs');return
            aid=row['aid'];key=None;extra_sent=False
            if row['hand']:
                s=raw['game_state']['screen_state']
                if aid==172:proof={'type':'confirm'}
                else:
                    j=aid-110;card=s['hand'][j];proof=dict(type='choose',choice_index=j,object_id=card['id'],object_uuid=card['uuid'])
                key=encode(current,aid,proof);cmd=key.command
            else:
                cmd=row['command']
                assert re.fullmatch(r'(?:play \d+(?: \d+)?|choose \d+|end|confirm|proceed|skip|leave|return|cancel|potion (?:use|discard) \d+(?: \d+)?)',cmd.lower()),cmd
                assert cmd.split()[0] in raw['available_commands'],cmd
            last=current;phase+=1;sent=cmd;time.sleep(.2);wire(cmd);deadline=now_time+100;query=now_time+6;save('running')
if __name__=='__main__':main(sys.argv[1])
