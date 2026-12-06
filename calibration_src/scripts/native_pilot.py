#!/usr/bin/env python3
"""One bounded native run, replayed independently in the simulator. No training."""
from __future__ import annotations
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import uuid
from native_runtime import ROOT, E7, instance, sha, write, parse_bridge_properties, expected_bridge_properties


def now():return datetime.now(timezone.utc).isoformat()
def read(p):return json.loads(Path(p).read_text())
def append(p,row):
    with Path(p).open('a') as f:f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())


def libraries(dest):
    sys.path.insert(0,str(dest/'transport_snapshot'))
    sys.path.insert(0,str(ROOT/'src'))
    sys.path.insert(0,str(ROOT/'vendor/sts-lightspeed-toolkit'))
    os.environ['STS_REPLAY_EXE']=str(ROOT/'build/upstream/sts_replay')
    from src.core.live_transport import LiveTransport
    from src.core.action import Action
    from src.core.action_rules import legal_action_ids
    from native_hand_profile import PROFILE, verify_imports
    if read(dest/'target.json').get('hand193_profile') == PROFILE:
        verify_imports(dest, sys.modules)
    from silent_env.native_compare import load_native_capture, compare_capture
    from verify.lightspeed_adapter import LightspeedAdapter
    from verify.replay import diff
    return LiveTransport,Action,legal_action_ids,load_native_capture,compare_capture,LightspeedAdapter,diff


def bind(dest,LiveTransport):
    process=read(dest/'process.json')
    if (dest/'process_exit.json').exists():raise RuntimeError('Recorded native process is terminal')
    os.kill(process['pid'],0)
    if sha(dest/'target.json')!=process['target_sha256']:raise RuntimeError('Native target changed after launch')
    target=read(dest/'target.json')
    for relative,item in target['files'].items():
        if sha(dest/relative)!=item['sha256']:
            if relative=='home/Library/Preferences/ModTheSpire/CommunicationMod/config.properties':
                actual=parse_bridge_properties((dest/relative).read_text())
                if actual!=expected_bridge_properties(dest):raise RuntimeError('Bridge config semantics changed')
                write(dest/'runtime_config_validation.json',{'initial_sha256':item['sha256'],'runtime_sha256':sha(dest/relative),
                      'exact_expected_properties':True,'normalization':'Java Properties timestamp and Unicode escape case',
                      'target_manifest_unchanged':True})
            else:raise RuntimeError('Native input/source drift: '+relative)
    if 'bootstrap_guard' in target and sha(dest/target['bootstrap_guard']['path'])!=target['bootstrap_guard']['sha256']:
        raise RuntimeError('Bootstrap guard receipt changed')
    active=read(dest/'bridge/active_session.json');session=Path(active['session_dir']);meta=read(session/'session.json')
    if (meta['launch_id']!=process['launch_id'] or meta['parent_pid']!=process['pid'] or
            Path(meta['runtime_root'])!=dest/'bridge'):raise RuntimeError('Bridge belongs to another launch')
    logs=list((dest/'native_oracle').glob('*/*.jsonl'))
    if len(logs)!=1:raise RuntimeError('Expected one independent oracle stream')
    startup=json.loads(logs[0].read_text().splitlines()[0])
    if (startup['kind']!='startup' or startup['data']['launch_id']!=process['launch_id'] or
            startup['data']['process_identity'].split('@')[0]!=str(process['pid'])):
        raise RuntimeError('Native oracle belongs to another launch')
    status=read(session/'status.json')
    if not status['running'] or status['pending'] or status['quarantine'] or status['policy_blocked']:
        raise RuntimeError('Bridge is busy or uncertain; do not retry')
    log=(dest/'launch.log').read_text(errors='replace')
    segment=log.split('Mod list:\n',1)[1].split('\n\n',1)[0]
    expected=set(target.get('expected_loaded_mods',['- basemod (5.56.0)','- CommunicationMod (1.2.1)','- nativegameoracle (0.8.0)']))
    actual={x.strip() for x in segment.splitlines() if x.strip()}
    if actual!=expected:raise RuntimeError('Unexpected loaded mod inventory: '+repr(actual))
    return LiveTransport(session,allow_experiment_controls=True),session,logs[0],startup


def reserve_native_start(dest):
    if read(dest/'target.json').get('fixture_mode') is True:
        raise RuntimeError('A fixture START belongs to its reserved fixture budget, not a natural-run start')
    ledger_path=ROOT/'reports/NATIVE_BUDGET.json';lock=ROOT/'reports/.native_budget.lock'
    with lock.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        inherited=read(E7/'case_ledger.json')
        ledger=read(ledger_path) if ledger_path.exists() else {'schema':'compact-native-budget-v1','reservations':[]}
        if any(r['instance']==dest.name for r in ledger['reservations']):raise RuntimeError('Start already reserved; no retry')
        maximum=inherited['natural_run_start_limit']
        if len(inherited['natural_runs'])+len(ledger['reservations'])>=maximum:raise RuntimeError('Approved natural-run budget exhausted')
        row={'instance':dest.name,'reservation_id':str(uuid.uuid4()),'reserved_utc':now(),
             'inherited_ledger_sha256':sha(E7/'case_ledger.json'),'inherited_starts':len(inherited['natural_runs']),
             'limit':maximum,'uncertain_start_consumes_budget':True}
        ledger['reservations'].append(row);write(ledger_path,ledger)
        return row


def prefix(source,target):
    data=source.read_bytes()
    if not data.endswith(b'\n'):data=data[:data.rfind(b'\n')+1]
    if not data:raise RuntimeError('No complete source prefix')
    target.write_bytes(data)
    return {'source':str(source),'complete_prefix_bytes':len(data),'sha256':sha(target),'full_stream_closed':False}


def point(dest,index,snapshot,native_log,session,adapter,load_capture,compare,diff,*,settled=False):
    from silent_env.semantic_audit import review_dead_weak
    label=f'{index:04d}'+('_settled' if settled else '')
    out=dest/'pilot/points'/label;out.mkdir(parents=True,exist_ok=False)
    write(out/'bridge_snapshot.json',snapshot.as_dict())
    refs={'native':prefix(native_log,out/'native_prefix.jsonl'),'bridge':prefix(session/'raw.jsonl',out/'bridge_prefix.jsonl')}
    metadata=snapshot.raw['capture_alignment']
    native_rows=[json.loads(x) for x in (out/'native_prefix.jsonl').read_text().splitlines()]
    scope={'native_session':metadata['native_session'],'bridge_session':snapshot.session,'bridge_sequence':snapshot.sequence,
           'native_after_sequence':0,'native_through_sequence':native_rows[-1]['seq']}
    capture=load_capture(out/'native_prefix.jsonl',metadata['capture_id'],bridge_log=out/'bridge_prefix.jsonl',scope=scope)
    write(out/'native_payload.json',capture.payload)
    write(out/'sim_state_audit_only.json',{'policy_input':False,'state':adapter.st})
    field_report=compare(capture,adapter.st,sim_source_kind='archived_replay',
        sim_provenance={'executable_sha256':sha(ROOT/'build/upstream/sts_replay'),'point':index,'policy_input':False})
    write(out/'native_sim_fields.json',field_report)
    review=review_dead_weak(capture,adapter.st)
    write(out/'semantic_review.json',review)
    # Explicitly partial common projection. Hidden draw order is not compared.
    left=adapter.project(snapshot.raw);right=adapter.project(adapter._snapshot())
    for value in [left,right]:
        if value.get('combat') is not None:value['combat']['draw']=sorted(value['combat']['draw'])
    delta=diff(left,right)
    # At run start, a missing Neow page/profile must not hide behind matching HP.
    if index==0 and adapter.st.get('cur_event')=='NEOW':
        actual=(snapshot.raw.get('game_state') or {}).get('screen_type')
        if actual!='EVENT':delta.append(('initial_ui_phase','EVENT/NEOW',actual))
    result={'point':index,'observation_kind':'bounded_settlement_query' if settled else 'after_command',
            'exact_native_capture':capture.evidence,'source_prefixes':refs,
            'partial_projection':'run+combat public IDs/numbers, unordered draw multiset; not all S fields',
            'partial_projection_diffs':delta,'native_field_counts':field_report['counts'],
            'known_semantic_review':review,
            'native_boundary':capture.payload.get('decision_boundary'),'full_fidelity_passed':False,'training_eligible':False}
    write(out/'comparison.json',result)
    return result


def unresolved_intent(raw):
    combat=(raw.get('game_state') or {}).get('combat_state') or {}
    return any(m.get('intent')=='DEBUG' and not m.get('is_gone')
               for m in combat.get('monsters',[]))


def settlement_core(raw):
    """A query may initialize an intent, but must not consume a game action."""
    core=deepcopy(raw.get('game_state'))
    if core is not None:
        for monster in (core.get('combat_state') or {}).get('monsters',[]):
            for key in list(monster):
                if key=='intent' or key.startswith('move_'):
                    del monster[key]
    return core


def reference_snapshot(dest,commands):
    row=commands[-1]
    path=dest/'pilot/settlements'/f"{row['index']:04d}.json"
    if not path.exists():return row['snapshot']
    receipt=read(path)
    if receipt.get('status')!='completed':
        raise RuntimeError('Previous settlement query is unresolved; no retry or action')
    if receipt.get('command_request_id')!=row['request_id']:
        raise RuntimeError('Settlement belongs to a different command')
    return receipt['snapshot']


def review_allows_partial_audit(report,review):
    from silent_env.semantic_audit import VERSION,source_sha256
    return (type(review) is dict and review.get('schema')==VERSION
            and review.get('source_sha256')==source_sha256()
            and review.get('audit_continue_admissible') is True
            and review.get('raw_mismatch_resolved') is False
            and review.get('training_eligible') is False
            and review.get('native_capture_id')==report['exact_native_capture']['capture_id']
            and len(review.get('raw_mismatch_fields',[]))==report['native_field_counts']['mismatch']
            and review.get('reviewed_projection_counts',{}).get('mismatch')==0)


def assert_comparison_clear(dest,row,*,review=None):
    suffix='_settled' if (dest/'pilot/settlements'/f"{row['index']:04d}.json").exists() else ''
    report=read(dest/'pilot/points'/f"{row['index']:04d}{suffix}"/'comparison.json')
    if (report['partial_projection_diffs'] or
            (report['native_field_counts']['mismatch'] and not review_allows_partial_audit(report,review))):
        raise RuntimeError('Previous comparison has unresolved differences; no game action may be dispatched')


def review_existing_point(dest,row,adapter,load_capture):
    """Recompute from pinned originals, never trust a stored waiver flag."""
    from silent_env.semantic_audit import review_dead_weak,source_sha256
    from silent_env.native_compare import json_hash
    out=dest/'pilot/points'/f"{row['index']:04d}"
    report=read(out/'comparison.json');evidence=report['exact_native_capture']
    archived=read(out/'sim_state_audit_only.json')['state']
    if json_hash(archived)!=json_hash(adapter.st):raise RuntimeError('Replayed state differs from original audit point')
    capture=load_capture(out/'native_prefix.jsonl',evidence['capture_id'],
                         bridge_log=out/'bridge_prefix.jsonl',scope=evidence['source_scope'])
    review=review_dead_weak(capture,adapter.st)
    path=out/('semantic_review_'+source_sha256()[:16]+'.json')
    if path.exists():
        if read(path)!=review:raise RuntimeError('Existing semantic review differs; no overwrite')
    else:write(path,review)
    return review


def settle_intent(dest,row,transport,native_log,session,adapter,load_capture,compare,diff,*,result_refresh=False):
    """At most one state query per command, never a repeated policy action."""
    before=transport.read_current()
    if not result_refresh and not unresolved_intent(before.raw):return before,None
    if result_refresh:
        report=read(dest/'pilot/points'/f"{row['index']:04d}"/'comparison.json')
        if not (report['partial_projection_diffs'] or report['native_field_counts']['mismatch']):
            raise RuntimeError('Diagnostic result refresh requires a recorded comparison difference')
    folder=dest/'pilot/settlements';folder.mkdir(exist_ok=True)
    path=folder/f"{row['index']:04d}.json"
    if path.exists():raise RuntimeError('Intent remains unresolved after a reserved query; no retry')
    receipt={'schema':'bounded-observation-settlement-v1','status':'reserved',
             'reason':'recorded_result_mismatch' if result_refresh else 'uninitialized_intent',
             'command_request_id':row['request_id'],'command_index':row['index'],
             'before':before.as_dict(),'driver_source_sha256':sha(Path(__file__)),
             'policy_action_repeated':False,'query_limit':1,'reserved_utc':now()}
    write(path,receipt)
    result=transport.query_state(timeout=15)
    write(folder/f"{row['index']:04d}_result.json",result.as_dict())
    if result.status!='query_observation' or result.after is None:
        raise RuntimeError('Intent query uncertain; no retry or action')
    same_core=settlement_core(before.raw)==settlement_core(result.after.raw)
    resolved=not unresolved_intent(result.after.raw)
    receipt.update(status='checking',
                   snapshot=result.after.as_dict(),core_unchanged=same_core,intent_resolved=resolved,
                   request_id=result.request_id,completed_utc=now())
    comparison=point(dest,row['index'],result.after,native_log,session,adapter,load_capture,compare,diff,settled=True)
    matches=not comparison['partial_projection_diffs'] and not comparison['native_field_counts']['mismatch']
    receipt.update(status='completed' if matches and resolved and (same_core or result_refresh) else 'rejected',
                   independent_comparison_clear=matches)
    write(path,receipt)
    if not resolved or (not same_core and not result_refresh):
        raise RuntimeError('Single state query did not settle intent without another game change; stopped')
    if not matches:
        raise RuntimeError('Settled observation differs from independent simulation; stopped')
    return result.after,comparison


def policy_for_frame(transport, frame, action_type, legal):
    if (frame.raw.get('game_state') or {}).get('screen_type') == 'HAND_SELECT' and hasattr(transport, 'hand_action_mask'):
        from silent_env.action193 import POLICY_VERSION
        # The pilot can confirm an independently witnessed choice even when the undo domain is unknown.
        read_mask = getattr(transport, "hand_executable_mask", transport.hand_action_mask)
        mask = read_mask(expected_snapshot=frame, action_version=POLICY_VERSION)
        return policy(frame.raw, action_type, lambda raw: [i for i, enabled in enumerate(mask) if enabled])
    return policy(frame.raw, action_type, legal)


def policy(raw,Action,legal):
    ids=legal(raw)
    if not ids:raise RuntimeError('No representable legal native action')
    gs=raw.get('game_state') or {};combat=gs.get('combat_state') or {};hand=combat.get('hand') or []
    if 172 in ids:return 172
    if gs.get('screen_type') in ('COMBAT_REWARD','CARD_REWARD'):
        picks=[i for i in ids if 110<=i<170]
        if picks:return picks[0]
    plays=[i for i in ids if i<70]
    if plays:
        def rank(i):
            card=hand[Action.from_id(i).card_index]
            return (card.get('cost',1)==0,card.get('type')=='ATTACK',-i)
        return max(plays,key=rank)
    if 170 in ids:return 170
    for control in [171,177,178]:
        if control in ids:return control
    choices=[i for i in ids if 110<=i<170]
    if choices:return choices[0]
    if 176 in ids:return 176
    raise RuntimeError('Pilot policy has no explicit supported action')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=['start','advance','recheck'])
    p.add_argument('--instance',required=True);p.add_argument('--max-actions',type=int,default=10)
    p.add_argument('--review-known-residue',action='store_true',
                   help='continue partial audit only after fresh narrow corpse-residue review; never training')
    a=p.parse_args()
    if not 1<=a.max_actions<=100:raise ValueError('Bound each call to 1..100 native actions')
    dest=instance(a.instance);L,A,legal,load_capture,compare,Adapter,diff=libraries(dest)
    transport,session,native_log,startup=bind(dest,L);pilot=dest/'pilot';header_path=pilot/'header.json'
    if a.operation=='start':
        if pilot.exists():raise RuntimeError('Pilot already started; no implicit restart')
        before=transport.read_current()
        if before.raw.get('in_game') is not False or 'start' not in before.raw.get('available_commands',[]):raise RuntimeError('Not at explicit start boundary')
        reservation=reserve_native_start(dest);pilot.mkdir()
        header={'schema':'compact-native-pilot-v1','started_utc':now(),'seed':'1','character':'THE_SILENT','ascension':20,
                'game_tips':'native_unmodified','playtime':'native_unfrozen','reservation':reservation,
                'launch_id':startup['data']['launch_id'],'bridge_session':transport.session,
                'native_session':startup['session'],'sim_executable_sha256':sha(ROOT/'build/upstream/sts_replay'),
                'model_training':False,'full_fidelity_passed':False,'final_act_assumption':'engine default true, requires profile verification'}
        write(header_path,header)
        result=transport.start('THE_SILENT',20,seed='1',timeout=40)
        write(pilot/'start_result.json',result.as_dict())
        if result.status!='observed_start' or result.after is None:raise RuntimeError('Native start uncertain/rejected; no retry')
        commands=[{'index':0,'command':result.command,'snapshot':result.after.as_dict(),'request_id':result.request_id}]
        append(pilot/'commands.jsonl',commands[0])
    else:
        header=read(header_path);commands=[json.loads(x) for x in (pilot/'commands.jsonl').read_text().splitlines()]
        if header['bridge_session']!=transport.session or header['sim_executable_sha256']!=sha(ROOT/'build/upstream/sts_replay'):
            raise RuntimeError('Pilot source/session drift')
        if transport.read_current().decision_hash!=reference_snapshot(dest,commands)['decision_hash']:
            raise RuntimeError('Native state changed outside the recorded command chain')
    adapter=Adapter(sections=('run','combat'))
    adapter.reset(header)
    try:
        for row in commands:adapter.step(row['command'])
        if a.operation=='start':
            comparison=point(dest,0,result.after,native_log,session,adapter,load_capture,compare,diff)
            print(json.dumps({'point':0,'native_started':True,'diffs':comparison['partial_projection_diffs'],'field_counts':comparison['native_field_counts']},ensure_ascii=False))
            return 1 if comparison['partial_projection_diffs'] else 0
        if a.operation=='recheck':
            after,comparison=settle_intent(dest,commands[-1],transport,native_log,session,adapter,load_capture,compare,diff,result_refresh=True)
            print(json.dumps({'point':commands[-1]['index'],'diagnostic_query_only':True,
                              'field_counts':comparison['native_field_counts'],
                              'diffs':comparison['partial_projection_diffs']},ensure_ascii=False),flush=True)
            return 0
        review=review_existing_point(dest,commands[-1],adapter,load_capture) if a.review_known_residue else None
        assert_comparison_clear(dest,commands[-1],review=review)
        for _ in range(a.max_actions):
            before,settled=settle_intent(dest,commands[-1],transport,native_log,session,adapter,load_capture,compare,diff)
            if settled is not None:
                print(json.dumps({'point':commands[-1]['index'],'intent_settled_by_one_query':True,
                                  'field_counts':settled['native_field_counts']},ensure_ascii=False),flush=True)
            action_id=policy_for_frame(transport,before,A,legal);command=A.from_id(action_id).to_command()
            # Sim preflight executes independently first; failure sends no native action.
            try:
                adapter.step(command)
            except Exception as exc:
                write(pilot/f'preflight_rejected_{len(commands):04d}_{uuid.uuid4().hex[:8]}.json',
                      {'command':command,'action_id':action_id,'before_raw_hash':before.raw_hash,
                       'native_dispatched':False,'error':str(exc),'driver_sha256':sha(Path(__file__))})
                raise
            result=transport.step(action_id,expected_snapshot=before,timeout=25)
            index=len(commands);write(pilot/f'attempt_{index:04d}.json',result.as_dict())
            if result.status!='observed_transition' or result.after is None:
                raise RuntimeError('Uncertain native action; no retry or further dispatch')
            source_hash=sha(Path(__file__));source_dir=pilot/'driver_sources';source_dir.mkdir(exist_ok=True)
            source_file=source_dir/(source_hash+'.py')
            if not source_file.exists():source_file.write_bytes(Path(__file__).read_bytes())
            row={'index':index,'command':command,'snapshot':result.after.as_dict(),'request_id':result.request_id,
                 'action_id':action_id,'driver_source_sha256':source_hash}
            append(pilot/'commands.jsonl',row);commands.append(row)
            comparison=point(dest,index,result.after,native_log,session,adapter,load_capture,compare,diff)
            reviewed=a.review_known_residue and review_allows_partial_audit(comparison,comparison['known_semantic_review'])
            print(json.dumps({'point':index,'command':command,'diffs':comparison['partial_projection_diffs'][:3],
                              'field_counts':comparison['native_field_counts'],'known_residue_reviewed':reviewed},ensure_ascii=False),flush=True)
            if comparison['partial_projection_diffs'] or (comparison['native_field_counts']['mismatch'] and not reviewed):
                return 1
            gs=result.after.raw.get('game_state') or {}
            if not result.after.raw.get('in_game') or gs.get('screen_type')=='GAME_OVER':break
        return 0
    finally:adapter.close()


if __name__=='__main__':raise SystemExit(main())
