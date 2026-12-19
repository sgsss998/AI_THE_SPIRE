#!/usr/bin/env python3
"""Bounded explicit fixture inputs. No natural reset, retries or state polling."""
import argparse
import fcntl
import json
from pathlib import Path
import sys
import time
from native_runtime import ROOT,instance,sha,write,now
from native_pilot import libraries,bind,prefix,append


def read(path):return json.loads(Path(path).read_text())


def capture(dest,transport,session,native_log,load_capture,label):
    snapshot=transport.read_current()
    if snapshot is None:raise RuntimeError('No native observation available')
    out=dest/'fixture_control/observations'/label;out.mkdir(parents=True,exist_ok=False)
    write(out/'bridge_snapshot.json',snapshot.as_dict())
    refs={'native':prefix(native_log,out/'native_prefix.jsonl'),'bridge':prefix(session/'raw.jsonl',out/'bridge_prefix.jsonl')}
    meta=snapshot.raw['capture_alignment']
    seq=json.loads((out/'native_prefix.jsonl').read_text().splitlines()[-1])['seq']
    scope={'native_session':meta['native_session'],'bridge_session':snapshot.session,
           'bridge_sequence':snapshot.sequence,'native_after_sequence':0,'native_through_sequence':seq}
    native=load_capture(out/'native_prefix.jsonl',meta['capture_id'],bridge_log=out/'bridge_prefix.jsonl',scope=scope)
    write(out/'native_payload.json',native.payload)
    write(out/'evidence.json',{'schema':'compact-native-fixture-point-v1','native':native.evidence,
          'source_prefixes':refs,'label':label,'sample_kind':'fixture','training_eligible':False})
    return snapshot,native,out


def start_fixture(dest,transport,session,native_log,load_capture):
    target=read(dest/'target.json');config=read(dest/'fixture_config.json');reservation=read(dest/'fixture_reservation.json')
    if target.get('fixture_mode') is not True:raise RuntimeError('Reserved fixture target required')
    before=transport.read_current()
    if before is None or before.raw.get('in_game') is not False or 'start' not in before.raw.get('available_commands',[]):
        raise RuntimeError('Native menu is not ready; nothing dispatched')
    control=dest/'fixture_control'
    if control.exists():raise RuntimeError('Fixture start was already attempted; no retry')
    control.mkdir();(control/'observations').mkdir()
    write(control/'header.json',{'schema':'compact-native-fixture-control-v1','created_utc':now(),
          'launch_id':reservation['launch_id'],'reservation_id':reservation['reservation_id'],
          'seed':target['fixture_seed'],'ascension':config['ascension'],'character':config['character'],
          'native_session':native_log.parent.name,'bridge_session':transport.session,
          'config_sha256':sha(dest/'fixture_config.json'),'target_sha256':sha(dest/'target.json'),
          'sample_kind':'fixture','natural_start_charged':False,'training_eligible':False})
    result=transport.start('THE_SILENT',config['ascension'],seed=target['fixture_seed'],timeout=40)
    write(control/'start_result.json',result.as_dict())
    if result.status!='observed_start' or result.after is None:
        raise RuntimeError('Fixture START is uncertain/rejected; no retry')
    # START can observe Neow before the one-shot fixture enters its native room.
    # Wait on local receipts/new observations only; never send another state or
    # policy request while initialization and intent creation are still running.
    deadline=time.monotonic()+40
    while time.monotonic()<deadline:
        receipt=read(dest/'fixture_receipt.json')
        if receipt.get('failed') is True:raise RuntimeError('Native fixture initialization failed; no retry')
        current=transport.read_current();g=(current.raw.get('game_state') or {}) if current else {}
        if (receipt.get('status')=='loaded_and_disabled' and g.get('room_phase')=='COMBAT'
                and g.get('screen_type')=='NONE' and current.raw.get('ready_for_command') is True):
            cs=g.get('combat_state') or {}
            if cs.get('monsters') and all(m.get('intent')!='DEBUG' for m in cs['monsters']):
                break
        time.sleep(.1)
    else:raise RuntimeError('No independently ready fixture after START; no retry')
    snapshot,native,out=capture(dest,transport,session,native_log,load_capture,'0000')
    g=snapshot.raw['game_state'];receipt=read(dest/'fixture_receipt.json')
    if (g['class']!='THE_SILENT' or g['ascension_level']!=config['ascension']
            or g['current_hp']!=config['hp'] or g['max_hp']!=config['max_hp'] or g['gold']!=config['gold']
            or native.payload['decision_boundary']['kind']!='COMBAT_WAIT'):
        raise RuntimeError('Declared fixture player/boundary mismatch; no action dispatched')
    expected=[(c['id'],c['upgrades']) for c in config['opening_hand']]
    observed=[(c['id'],c['upgrades']) for c in g['combat_state']['hand']]
    if observed[:len(expected)]!=expected:raise RuntimeError('Native opening prefix differs from declaration')
    write(control/'initialization_check.json',{'schema':'compact-fixture-initialization-check-v1',
          'declared_player_and_prefix_equal':True,'native_initialization_count':receipt['initializations'],
          'native_intents_not_DEBUG':True,'exact_capture':native.evidence,'fixture':True,
          'ready_for_policy_certificate':False,'training_eligible':False})
    with (ROOT/'reports/.native_budget.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);p=ROOT/'reports/NATIVE_FIXTURE_BUDGET.json';ledger=read(p)
        match=[r for r in ledger['reservations'] if r['reservation_id']==reservation['reservation_id']]
        if len(match)!=1:raise RuntimeError('Fixture budget reservation lost')
        match[0].update(actual_initialization_observed=True,initialization_count=receipt['initializations'],observed_utc=now())
        temporary=p.with_suffix('.tmp');write(temporary,ledger);temporary.replace(p)
    print(json.dumps({'started_fixture':True,'label':'0000','hand':[c[0] for c in observed],
          'enemy_intents':[m['intent'] for m in g['combat_state']['monsters']],
          'no_external_state_query':True,'training_eligible':False}),flush=True)


def step_fixture(dest,transport,session,native_log,load_capture,action_id,*,expected_snapshot=None):
    if not (dest/'fixture_control/initialization_check.json').exists():raise RuntimeError('Verified initial fixture observation required')
    control=dest/'fixture_control'
    # A rejected, undispatched attempt is still evidence. Never overwrite it
    # when a later, independently observed frame makes another input legal.
    attempt_id=1+max((int(p.stem.split('_')[1]) for p in control.glob('attempt_*.json')),default=0)
    if attempt_id>1:
        last=read(control/f'attempt_{attempt_id-1:04d}.json')
        if last.get('status')!='observed_transition' and last.get('command') is not None:
            raise RuntimeError('Prior input dispatch unresolved; no further fixture action')
    before=transport.read_current()
    if expected_snapshot is not None and (before.session,before.sequence,before.raw_hash)!=expected_snapshot:
        raise RuntimeError('The reviewed observation changed before dispatch')
    result=transport.step(action_id,expected_snapshot=before,timeout=25)
    identifier=1+max((int(p.name) for p in (control/'observations').iterdir() if p.is_dir() and p.name.isdecimal()),default=-1)
    attempt=control/f'attempt_{attempt_id:04d}.json'
    if attempt.exists():raise RuntimeError('Existing attempt receipt; refusing overwrite')
    write(attempt,result.as_dict())
    if result.status!='observed_transition' or result.after is None:
        raise RuntimeError('Fixture action uncertain/rejected; no retry')
    snapshot,native,out=capture(dest,transport,session,native_log,load_capture,f'{identifier:04d}')
    if snapshot.raw_hash!=result.after.raw_hash:
        raise RuntimeError('A later observation arrived after action result; both retained, no next action')
    append(dest/'fixture_control/actions.jsonl',{'index':identifier,'attempt_index':attempt_id,'action_id':action_id,'command':result.command,
           'request_id':result.request_id,'before':before.as_dict(),'after':result.after.as_dict(),
           'driver_sha256':sha(Path(__file__)),'sample_kind':'fixture'})
    g=snapshot.raw.get('game_state') or {}
    print(json.dumps({'label':f'{identifier:04d}','command':result.command,'screen':g.get('screen_type'),
          'choice_list':g.get('choice_list'),'hand':[c['id'] for c in (g.get('combat_state') or {}).get('hand',[])],
          'training_eligible':False}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=['start','step'])
    p.add_argument('--instance',required=True);p.add_argument('--action-id',type=int)
    a=p.parse_args();dest=instance(a.instance);L,A,legal,load_capture,compare,Adapter,diff=libraries(dest)
    transport,session,native_log,startup=bind(dest,L)
    if a.operation=='start':start_fixture(dest,transport,session,native_log,load_capture)
    elif a.action_id is None:raise ValueError('Explicit A189 native action ID required')
    else:step_fixture(dest,transport,session,native_log,load_capture,a.action_id)


if __name__=='__main__':main()
