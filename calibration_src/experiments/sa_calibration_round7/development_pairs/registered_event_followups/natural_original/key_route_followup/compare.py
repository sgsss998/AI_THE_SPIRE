"""Compare both complete original executions and the actual decision before selecting the elite."""
from pathlib import Path
import gzip,json
from collections import Counter
from .. import plan,audit,original
from .original import LOCAL
from .commitment import linked_claim,explain
from copy import deepcopy


def read(folder,name):
    return [json.loads(x) for x in gzip.open(folder/name,'rt')]


def game(snapshot):
    return snapshot['raw']['game_state']


def comparable(value):
    if isinstance(value,list):return [comparable(v) for v in value]
    if isinstance(value,dict):return {k:comparable(v) for k,v in value.items() if k!='uuid'}
    return value


def source_capture(snap,lookup):
    note=snap['raw']['capture_alignment'];n=note['native_record_sequence']
    assert note['status']=='recorded_equal' and lookup[n]['kind']=='native_capture'
    q=lookup[n]['data'];assert q['pre']==q['post']
    return n,q['post']


def core_control(row):
    command=row['command'].split()
    return command[:3] if command[0]=='r7hand' else command


def result():
    slow=plan.HERE/'3839-cleared';fast=LOCAL/'3839-fast'
    io=plan.io;assert io.read(fast/'PLAN.json')==io.read(slow/'PLAN.json')
    checked=original.bind(audit.run,HERE=LOCAL);checked(3839,'fast')
    full=io.read(fast/'AUDIT.json');assert full['natural'] and full['mapped_model_inputs']==186 and full['original_inputs']==188
    a=read(slow,'ACTIONS.jsonl.gz');b=read(fast,'ACTIONS.jsonl.gz')
    raw=read(fast,'native_oracle.jsonl.gz');logs={r['seq']:r for r in raw};wire=read(fast,'wire.jsonl.gz')
    assert len(a)==len(b) and all(core_control(x)==core_control(y) for x,y in zip(a,b))
    sides=[('before',a[0],b[0])]+[('after',i,j) for i,j in zip(a,b)]
    first=None;differences=[];fields=Counter()
    physical_seen={};physical_reverse={};checks=0;order_misses=[]
    def physical(left,right,n,path=''):
        nonlocal checks
        if isinstance(left,dict) and isinstance(right,dict):
            if 'uuid' in left and 'uuid' in right and left.get('id')==right.get('id'):
                one,two=left['uuid'],right['uuid'];checks+=1
                if (one in physical_seen and physical_seen[one]!=two or two in physical_reverse and physical_reverse[two]!=one):
                    order_misses.append([n,path,left.get('id'),one,two])
                else:physical_seen[one]=two;physical_reverse[two]=one
            for k in left.keys()&right.keys():physical(left[k],right[k],n,path+'/'+k)
        elif isinstance(left,list) and isinstance(right,list):
            for idx,(x,y) in enumerate(zip(left,right)):physical(x,y,n,f'{path}/{idx}')
    for i,(side,ar,br) in enumerate(sides):
        av,bv=game(ar[side]),game(br[side]);dif={}
        for k in av.keys()|bv.keys():
            if comparable(av.get(k))!=comparable(bv.get(k)):dif[k]=[comparable(av.get(k)),comparable(bv.get(k))]
            fields[k]+=1
        if dif:
            differences.append(dict(native_after=i,fields=dif))
            if first is None:first=i
        physical(av,bv,i)
    window=[]
    for i in (162,163,164,165):
        r=b[i-1];n,g=source_capture(r['before'],logs);m,post=source_capture(r['after'],logs)
        actual=next(w for w in wire if w['index']==i-1 and w['command']==r['command'] and w['sequence']==r['before']['sequence'])
        when=actual['at']*1000
        last=next(x for x in reversed(raw) if x['kind']=='native_state' and x['unix_ms']<=when)
        gg=game(r['before']);after=game(r['after'])
        window.append(dict(native_input=i,command=r['command'],at_ms=when,before_capture=n,after_capture=m,
            previous_native_state_at_send=last['seq'],sapphire_at_send=last['data']['payload']['public_run_keys']['sapphire'],
            before_key=g['public_run_keys']['sapphire'],after_key=post['public_run_keys']['sapphire'],
            before_screen=gg['screen_type'],after_screen=after['screen_type'],before_node=gg['screen_state'].get('current_node'),
            offered_nodes=gg['screen_state'].get('next_nodes'),before_floor=gg['floor'],after_floor=after['floor']))
    registered=linked_claim(b[162]);assert registered and registered['linked_relic']=='Blue Candle'
    for row_idx in (163,164,165):
        item=window[row_idx-162]
        item['key_semantics_after']=explain(item['after_key'],registered,b[row_idx-1]['after'])
    invalid={}
    for label in ('choose_relic','missing_link','offer_still_open','stale_capture','other_session'):
        bad=deepcopy(b[162]);s=bad['before']['raw']['game_state']['screen_state']
        if label=='choose_relic':bad['command']='choose 0'
        elif label=='missing_link':s['rewards'][1]['link']={'id':'another relic'}
        elif label=='offer_still_open':bad['after']['raw']['game_state']['screen_state']['rewards']=s['rewards']
        elif label=='stale_capture':bad['after']['sequence']=bad['before']['sequence']
        else:bad['after']['session']='another game'
        invalid[label]=linked_claim(bad) is None
    assert all(invalid.values())
    key=next(r for r in raw if r['kind']=='native_state' and r['data']['payload'].get('public_run_keys',{}).get('sapphire'))
    fork=window[-1]
    assert fork['command']=='choose 0' and fork['before_node']=={'symbol':'T','x':3,'y':8}
    assert fork['offered_nodes']==[{'symbol':'E','x':3,'y':9}] and fork['after_floor']==10
    # Prove that the first two commands were consumed by the original game before the timed grant.
    assert not window[-2]['sapphire_at_send'] and not fork['sapphire_at_send']
    assert fork['at_ms']<key['unix_ms']
    movement=next(r for r in raw if r['kind']=='native_state' and r['unix_ms']>=fork['at_ms'] and
                  r['data']['payload']['decision_boundary']['kind']=='TRANSITION')
    destination=next(r for r in raw if r['kind']=='native_state' and r['unix_ms']>=fork['at_ms'] and r['data']['payload']['floor']==10)
    assert movement['seq']<=destination['seq']
    movement_receipts=[dict(record=r['seq'],time_ms=r['unix_ms'],floor=r['data']['payload']['floor'],
        screen=r['data']['payload']['screen'],boundary=r['data']['payload']['decision_boundary']['kind'],
        sapphire=r['data']['payload']['public_run_keys']['sapphire']) for r in (movement,destination)]
    terminal=game(b[-1]['after']);assert terminal['screen_type']=='GAME_OVER' and terminal['current_hp']==0
    terminal_key=source_capture(b[-1]['after'],logs)[1]['public_run_keys']['sapphire'];assert terminal_key
    data=dict(original_archive=io.sha(slow/'RESULT.json'),fast_archive=io.sha(fast/'RESULT.json'),signed_inputs=io.sha(fast/'PLAN.json'),
        settled_claim=registered,negative_claims=invalid,original_inputs=len(b),registered_inputs=full['mapped_model_inputs'],natural_floor=terminal['floor'],terminal_hp=terminal['current_hp'],terminal_gold=terminal['gold'],
        terminal_key=terminal_key,all_commands_same_targets=True,checks_by_original_state_field=dict(fields),window=window,original_movement=movement_receipts,automatic_key=dict(
            record=key['seq'],floor=key['data']['payload']['floor'],screen=key['data']['payload']['screen'],time_ms=key['unix_ms']),
        first_raw_original_difference=first,original_differences=differences,uuid_occurrences=checks,physical_ids=len(physical_seen),
        identity_exceptions=order_misses,model_differences=[dict(native_after=d['native_after'],fields=sorted(d['fields'])) for d in full['raw_differences'] if set(d['fields'])!={'hand'}])
    io.write(LOCAL/'COMPARISON.json',data)
    print('fast',window,'observed original differences',[(d['native_after'],list(d['fields'])) for d in differences],
          'uuid',checks,len(physical_seen),len(order_misses),flush=True)
    return data


if __name__=='__main__':result()
