from collections import Counter
from copy import deepcopy
import gzip,json
from .proof import checked
from .plan import HERE,io,edition


def verify(index,tag):
    dest=HERE/f'{index}-{tag}'
    a=io.read(dest/'AUDIT.json');r=io.read(dest/'RESULT.json');plan=io.read(dest/'PLAN.json')
    assert a['original']==io.sha(dest/'RESULT.json') and a['signature']==edition.interface_signature().state_sha256
    assert plan['signature']==a['signature'] and r['plan']==io.sha(dest/'PLAN.json')
    assert r['files'] and all(io.sha(dest/name)==digest for name,digest in r['files'].items())
    groups=Counter(k for d in a['raw_differences'] for k in d['fields']);raw=[json.loads(z) for z in gzip.open(dest/'ACTIONS.jsonl.gz','rt')]
    align=io.read(dest/'ALIGNMENT.json');verified=[];hand_rows={b['native_input']:b for b in a['hand_order']}
    for f in a['raw_differences']:
        if 'hand' not in f['fields']:continue
        n=f['native_after'];h=hand_rows.get(n+1)
        if not h:continue
        current=raw[n]['before']['raw']['game_state']['screen_state']['hand'];as_reported=f['fields']['hand']
        assert [[c['id'],c['upgrades']] for c in current]==as_reported['original']
        assert [c['uuid'] for c in current]==h['physical_hand']
        verified.append(n)
    negatives=[]
    for op in ('replace','undo'):
        source=next((s for s in raw if s['command'].startswith('r7hand '+op+' ')),None)
        if not source:continue
        true=checked(source)
        for name in ('wrong_target','wrong_session','lost_card','forged_receipt'):
            broken=deepcopy(source)
            if name=='wrong_target':broken['command']=' '.join(broken['command'].split()[:3])+' 00000000-0000-4000-8000-000000000000'
            elif name=='wrong_session':broken['after']['session']='another original game'
            elif name=='lost_card':broken['after']['raw']['game_state']['screen_state']['hand'].pop()
            else:broken['hand_receipt']['target_uuid']='00000000-0000-4000-8000-000000000000'
            try:checked(broken)
            except ValueError as ex:negatives.append(dict(action=op,case=name,rejected=str(ex)))
            else:raise ValueError(('invalid receipt accepted',op,name,true))
    original_cards=[]
    for pair in a['big_fish']:
        if pair['command']=='choose 2':
            prior=pair['before']['deck'];after=pair['after']['deck']
            assert len(after)==len(prior)+1 and after[:-1]==prior and after[-1][0]=='Regret'
            original_cards.append(dict(native_input=pair['native_input'],curse=after[-1],prior_cards=len(prior),
                gained_relic=pair['after']['relics'][-1][0],belt_before=len(pair['before']['belt']),belt_after=len(pair['after']['belt'])))
    # Locate the first actual discrepancy outside the physical order explicitly represented in S.
    remaining=[]
    for d in a['raw_differences']:
        fields=dict(d['fields'])
        if d['native_after'] in verified:fields.pop('hand')
        if fields:remaining.append(dict(native_after=d['native_after'],model_after=d['model_after'],fields=fields))
    return dict(index=index,tag=tag,original_inputs=a['original_inputs'],mapped=a['mapped_model_inputs'],extra=len(a['extra']),
        floor=a['terminal_floor'],hp=a['terminal_hp'],natural=a['natural'],checked_groups=a['total_groups'],
        hand_decisions=a['checked_hand_decisions'],physical_changes=dict(Counter(v['type'] for v in a['physical_hand_changes'])),
        guessed_order_raw=groups['hand'],hand_geometries_verified=verified,raw_differences=dict(groups),remaining=remaining,
        rejected=negatives,acquired_at_big_fish=original_cards,big_fish=[(b['native_input'],b['command']) for b in a['big_fish']])


def run():
    names=('first','witnessed','published','smith','cleared')
    originals=[verify(3494,'first')]+[verify(3839,tag) for tag in names]
    assert originals[0]['natural'] and originals[0]['mapped']==78
    assert originals[-1]['natural'] and originals[-1]['mapped']==186
    assert originals[0]['extra']==1 and originals[-1]['physical_changes']['undo']>0
    before=HERE/'3839-witnessed'
    prior=io.read(before/'RESULT.json')
    native=[json.loads(x) for x in gzip.open(before/'native_oracle.jsonl.gz','rt')]
    stops=[x for x in native if x['kind']=='native_state'];last=stops[-1]['data']['payload'];lastuid=prior['pending'].split()[-1]
    assert prior['status']=='unconfirmed_native_input' and last['selection']['selected']==[] and last['hand'][-1]['uuid']==lastuid
    closure=dict(last_transport_confirmed=50,original_undo_applied=51,ordered_hand=[[c['id'],c['uuid']] for c in last['hand']],
        pending=prior['pending'],native_record=stops[-1]['seq'],native_log=io.sha(before/'native_oracle.jsonl.gz'))
    assert not originals[0]['remaining']
    affected=originals[-1]['remaining']
    assert [(d['native_after'],set(d['fields'])) for d in affected]==[(163,{'keys'}),(170,{'all_player_powers'}),(188,{'enemy_intents','incoming'})]
    assert affected[0]['fields']['keys']==dict(model=[False,False,True],original=[False,False,False])
    power=affected[1]['fields']['all_player_powers']
    assert power['original']=={'infiniteblades':1,'duplicationpower':1} and power['model']=={'infiniteblades':1,'duplication':1}
    from .key_window.verify import inspect
    review=inspect();io.write(HERE/'key_window/VERIFIED.json',review)
    assert originals[-1]['hand_decisions']>60 and len(originals[-1]['rejected'])==8
    history=dict(early_hand_handler=io.sha(HERE/'3839-witnessed/RetailHand.original.txt'),notifying_hand_handler=io.sha(HERE/'RetailHand.java'),
        pre_smith_peer=io.sha(HERE/'3839-published/peer.original.txt'),smith_peer=io.sha(HERE/'peer.py'),
        pre_mushroom_driver=io.sha(HERE/'3839-smith/driver.original.txt'),leave_driver=io.sha(HERE/'driver.py'))
    io.write(HERE/'SUMMARY.json',dict(edition=edition.interface_signature().state_sha256,original=originals,assessment=review,unpublished_original_undo=closure,transport_sources=history))
    files={str(f.relative_to(HERE)):io.sha(f) for f in sorted(HERE.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and 'key_route_followup' not in f.relative_to(HERE).parts and f!=HERE/'FILES.json'}
    io.write(HERE/'FILES.json',dict(signature=edition.interface_signature().state_sha256,files=files,
        parent_receipt=io.sha(HERE.parent/'FILES.json')))
    print(len(files),io.sha(HERE/'FILES.json'),flush=True)


if __name__=='__main__':run()
