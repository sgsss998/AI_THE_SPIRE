"""Check the immutable original first, then replay its actual inputs on the frozen public interface."""
import argparse
from collections import Counter
import importlib
import json
from pathlib import Path
import re
import time

from .offscreen_probe import ROOT, digest
from .collect_fresh import write_json


def rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def read(path):
    return json.loads(path.read_text())


def validate_freeze(path,manifest=None,check_runtime=True):
    frozen = read(path)
    required = {'edition','environment','suite_sha256','input_hashes','release_commit'}
    optional={'schema','created','created_utc','suite','gates','notes','release_branch','freeze_id','frozen_at'}
    if set(frozen)-required-optional:raise ValueError('Unrecognized freeze fields: '+str(sorted(set(frozen)-required-optional)))
    if not required <= set(frozen):
        raise ValueError('Incomplete freeze or unknown freeze layout')
    if not re.fullmatch('[0-9a-f]{64}',frozen['suite_sha256']) or not re.fullmatch('[0-9a-f]{40}',frozen['release_commit']):
        raise ValueError('Invalid release or suite identity')
    env=frozen['environment']
    if frozen['edition']!=env['entry'] or not frozen['input_hashes']:
        raise ValueError('Frozen edition and environment disagree')
    if manifest:
        batch=read(manifest)
        if batch.get('environment')!=env or batch.get('input_hashes')!=frozen['input_hashes']:
            raise ValueError('Simulator acceptance manifest disagrees with the freeze')
    for name,expected in frozen['input_hashes'].items():
        file=(ROOT/name).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file() or digest(file)!=expected:
            raise ValueError('Frozen input differs: '+name)
    if check_runtime and importlib.import_module(frozen['edition']).interface_signature().metadata()!=env['interface']:
        raise ValueError('Runtime differs from frozen S/A signature')
    return frozen['edition']


def archived_source(folder,start,key,legacy):
    location=Path(start[key])
    if not location.is_absolute():
        target=(folder/location).resolve()
        if not target.is_relative_to(folder.resolve()):raise ValueError('Original evidence pointer escapes archive')
        return target
    cached=folder/legacy
    return cached if cached.is_file() else location


def check_original(folder, dev=False):
    result=read(folder/'RESULT.json');start=read(folder/'START_INPUT.json')
    if result['status']!='natural_terminal':raise ValueError('Original game has no natural terminal seal')
    rehearsed=bool(start.get('development_archive'))
    if dev!=rehearsed:raise ValueError('Historical and blind samples cannot be mixed')
    stamp=result['freeze_sha256']
    source=archived_source(folder,start,'freeze','freeze-source')
    if stamp!=start['freeze_sha256'] or stamp!=digest(source):raise ValueError('Freeze changed')
    for name,key in [('ACTIONS.jsonl','trace_sha256'),('wire.jsonl','wire_sha256'),('packets.jsonl','packets_sha256')]:
        if digest(folder/name)!=result[key]:raise ValueError('Original trace changed: '+name)
    for name,pin in result['native_logs'].items():
        if digest(folder/name)!=pin:raise ValueError('Original callback stream changed')
    journal=rows(folder/'ACTIONS.jsonl');wire=rows(folder/'wire.jsonl');packet_rows=rows(folder/'packets.jsonl')
    opens=[r['command'] for r in wire if r['command'].split()[0]=='start']
    seed=read(folder/'SEED.json');save=read(folder/'AUTOSAVE_SEED.json')
    if dev:
        if opens!=['start THE_SILENT 20 '+seed['seed_argument']]:raise ValueError('Historical seed or extra start')
    elif (opens!=['start THE_SILENT 20'] or start['seed_argument'] is not None or seed['seed_argument'] is not None
          or save['seed_set'] is not False):raise ValueError('Expected exactly one blank original start')
    signed=seed['seed']
    if signed!=result['seed'] or signed!=save['seed']:raise ValueError('Seed receipt mismatch')
    if not dev:
        inventory=archived_source(folder,start,'seed_inventory','prior-seeds.json')
        if digest(inventory)!=start['seed_inventory_sha256']:raise ValueError('Seed inventory changed')
        prior=read(inventory);prior=prior['seeds_u64'] if isinstance(prior,dict) else prior
        if signed%(1<<64) in prior:raise ValueError('Historical seed in blind sample')
    if not journal or result['actions']!=len(journal) or [r['index'] for r in journal]!=list(range(1,len(journal)+1)):
        raise ValueError('Incomplete record sequence')
    if not result['terminal']['raw']['game_state']['screen_type']=='GAME_OVER' or result['terminal']!=journal[-1]['after']:
        raise ValueError('Last original action does not reach game over')
    for row in journal:
        for phase in ('before','after'):
            game=row[phase]['raw']['game_state']
            if (game['seed'],game['class'],game['ascension_level'])!=(signed,'THE_SILENT',20):
                raise ValueError('Original seed, class, or difficulty changed')
    inputs=[(r['index'],r['command']) for r in wire if r['command'].split()[0] not in ('state','ready','start')]
    expected=[]
    for row in journal:
        expected.append((row['index']-1,row['command']))
        if extra:=row.get('cursor_settlement'):
            if not start.get('original_cursor_rules_sha256'):
                raise ValueError('An original cursor operation has no capture rule declaration')
            expected.append((row['index']-1,extra['command']))
    if inputs!=expected:
        raise ValueError('Every issued original input must have a witnessed transition or cursor receipt')
    packets={(r['session'],r['sequence']):r for r in packet_rows}
    if len(packets)!=len(packet_rows):raise ValueError('Duplicate original packet')
    calls=bind_native(journal,packets,[folder/p for p in result['native_logs']],start['launch_id'])
    return journal,calls,dict(seed=signed%(1<<64),natural_original=result['terminal']['raw']['game_state']['screen_state'],
                              development_replay=dev,freeze_sha256=stamp,journal_sha256=result['trace_sha256'])


def bind_native(journal,packets,logs,launch):
    from experiments.sa_calibration_round3.fresh import replay as view
    from silent_env.native_compare import verify_capture_record
    from .cursor_controls import verifies
    native={};calls=[]
    if len(logs)!=1:raise ValueError('Expected one uninterrupted original JVM and native callback stream')
    for path in logs:
        records=rows(path);starts=[r for r in records if r['kind']=='startup']
        if len(starts)!=1 or starts[0]['data'].get('launch_id')!=launch or starts[0]['data'].get('policy_input') is not False:
            raise ValueError('External raw evidence belongs to a different or policy-feeding game process')
        for row in records:
            if row['kind']=='native_capture':
                key=row['data']['capture_id']
                if key in native:raise ValueError('Repeated native capture identifier')
                native[key]=row
            elif row['kind']=='native_card_invoked':calls.append((row['seq'],row['data']))
    view.NATIVE.clear()
    for row in journal:
        settlement=row.get('cursor_settlement')
        snapshots=[row['before'],row['after']] if not settlement else [row['before'],settlement['before'],row['after']]
        for snap in snapshots:
            key=snap['session'],snap['sequence']
            if key in view.NATIVE:continue
            record=packets[key]
            if record['raw']!=snap['raw'] or record['raw_hash']!=snap['raw_hash']:raise ValueError('Original snapshot changed')
            tag=snap['raw']['capture_alignment'];cid=tag['capture_id']
            cap=verify_capture_record(native[cid],bridge_row=record,scope=dict(native_session=tag['native_session'],
                bridge_session=key[0],bridge_sequence=key[1],native_after_sequence=0,native_through_sequence=tag['native_record_sequence']))
            if not cap.evidence['exact_capture_binding']:raise ValueError('Unbound native snapshot')
            view.NATIVE[key]=cap.payload
        if settlement:
            before,after=settlement['before'],row['after']
            initial=row['before']
            lo,hi=[snap['raw']['capture_alignment']['native_record_sequence'] for snap in (before,after)]
            witnessed=(initial['session']==before['session'] and initial['sequence']<before['sequence']
                       and all(before['raw']['game_state'][field]==initial['raw']['game_state'][field]
                               for field in ('seed','class','ascension_level'))
                       and not any(lo<sequence<=hi for sequence,_ in calls))
            if not witnessed or not verifies(
                settlement['command'],before,after,view.NATIVE[before['session'],before['sequence']],
                view.NATIVE[after['session'],after['sequence']]
            ):
                raise ValueError('Original cursor operation lacks an unchanged and released game state')
    return calls


def native_hand_actions(snap,capture):
    game=snap['raw']['game_state']
    if game['screen_type']!='HAND_SELECT':return None
    rule=capture['independent_legal_actions']
    if not rule['boundary']['admissible']:raise ValueError('Native hand selection was not settled')
    menu=game['screen_state'];actions=[]
    for item in rule['semantic_actions']:
        if item['type']=='confirm':
            actions.append(172);continue
        if item['type']=='choose':side,ix,offset='hand','choice_index',110
        elif item['type']=='unchoose':side,ix,offset='selected','selected_index',179
        else:raise ValueError('Unknown original hand selection control')
        i=item[ix];card=menu[side][i]
        if card['uuid']!=item['object_uuid'] or card['id']!=item['object_id']:raise ValueError('Unbound original hand row')
        actions.append(offset+i)
    return sorted(set(actions))


def canonical_power_names(game,native):
    # The English name printed by this same retail instance and its power ID differ.
    # Restrict both identities to the retail classes and spellings verified by the native capture.
    def mapped(powers):
        aliases={}
        for power in powers:
            pair=power['id'],power['name']
            to={('Anger','Enrage'):'enrage',('Flex','Strength Down'):'losestrength'}.get(pair)
            if to:aliases[power['id'].lower()]=to
        return aliases
    def rename(row,powers):
        aliases=mapped(powers)
        return {aliases.get(key,key):value for key,value in row.items()}
    cb=game['combat_state']
    native['all_player_powers']=rename(native['all_player_powers'],cb['player']['powers'])
    for label,living in [('all_living_monster_powers',True),('corpse_powers',False)]:
        monsters=[m for m in cb['monsters'] if (m['current_hp']>0 and not m.get('is_gone'))==living]
        native[label]=[rename(r,m['powers']) for r,m in zip(native[label],monsters,strict=True)]
    return native


def adjudicate(folder,edition,dev=False):
    interface=importlib.import_module(edition)
    sig=interface.interface_signature()
    if sig.actions!=193:
        from ..seven_runner import native
        return native.adjudicate(folder,edition,dev)
    from experiments.sa_calibration_round7 import retail
    from experiments.sa_calibration_round6.fresh.replay import mechanics
    from experiments.sa_calibration_round3.fresh import replay as view
    journal,calls,meta=check_original(folder,dev)
    sig=sig.metadata()
    check=retail.make_comparator(sig)
    groups=Counter();snapshots=set();casts=[];problems=[]
    for row in journal:
        snap=row['before']
        native_legal=native_hand_actions(snap,view.NATIVE[snap['session'],snap['sequence']])
        if native_legal is not None:
            if row['aid'] not in native_legal:raise ValueError('Selected hand operation was not allowed by the original game')
            row['legal']=native_legal
        lo,hi=[row[k]['raw']['capture_alignment']['native_record_sequence'] for k in ('before','after')]
        hit=[(seq,data) for seq,data in calls if lo<seq<=hi]
        if hit:casts.append(dict(index=row['index'],command=row['command'],actual=[dict(seq=i,card=c['card']['id'],target=c.get('target')) for i,c in hit]))
        # Actual original callback counts matter even for a single command. Only a checked
        # private hand confirmation has a reviewed adapter for an incidental card cast.
        if row['wire_type']=='private_hand_key' and hit:
            row['wire_type']='physical_hand_key'
        elif hit and (len(hit)>1 or row['command'].split()[0]!='play'):
            problems.append(dict(index=row['index'],kind='additional_native_cast_needs_binding',callbacks=[n for n,_ in hit]))
    def compare(engine,frame,snap):
        key=snap['session'],snap['sequence']
        extra={}
        original=dict(snap['raw']['game_state'])
        capture=view.NATIVE[key]
        original['public_run_keys']=capture['public_run_keys']
        if original.get('combat_state') and frame.state.vector[7]:
            from experiments.sa_calibration_round7.boss_receipts import decoded
            native,model=decoded(original,frame,engine)
            native=canonical_power_names(original,native)
            for label in ('draw_multiset','discard_multiset','exhaust_multiset','incoming','all_player_powers','all_living_monster_powers','corpse_powers'):
                if label in native:extra[label]=(native[label],model[label])
        if key not in snapshots:
            measured=set(view.original(snap))
            if original['screen_type']=='HAND_SELECT':measured.discard('hand_cost_playable_target')
            snapshots.add(key);groups.update(measured);groups.update(('terminal','won'));groups.update(extra.keys())
        differences=check(engine,frame,snap)
        for label,(actual,model) in extra.items():
            if actual!=model:differences[label]=dict(original=actual,model=model)
        return differences
    result,_=retail.wall.retail_replay(journal,calls,seed=meta['seed'],session_factory=interface.make_session,
        engine_factory=interface.make_engine,compare_frame=compare,map_input=retail.original_action,inspect_before=retail.inspect)
    for row in result['rows']:
        review=row['action_review']
        for kind in ('missing','unbound','unmatched_model_actions'):
            if review[kind]:problems.append(dict(index=row['index'],kind=kind,evidence=review[kind]))
    for row in result['rows']:
        for phase in ('before','after'):
            subst={key:value for key,value in row.get(phase,{}).items() if key!='page'}
            if subst:problems.append(dict(index=row['index'],phase=phase,kind='state',fields=subst))

    if result['stop']:problems.append(dict(kind='replay_stopped',**result['stop']))
    problems.sort(key=lambda r:(r['index'],{'before':0,'after':2}.get(r.get('phase'),1)))
    causes={'state':'State or transition differs. Rule vs RNG cause requires an independent counterexample.',
            'unbound':'Native-to-model object binding lacks evidence.',
            'missing':'An original action has no executable public model option.',
            'unmatched_model_actions':'The model offers an action not yet bound to original evidence.',
            'replay_stopped':'See operation, public mask and real object identities.'}
    for item in problems:item['diagnosis']=causes.get(item['kind'],'Additional native callback needs physical binding.')

    reached=result['completed_inputs']==len(journal)
    return dict(**meta,edition=edition,signature=sig,checked_original_inputs=result['completed_inputs'],original_inputs=len(journal),
                naturally_replayed=reached and not result['stop'],measured_fields=dict(sorted(groups.items())),
                distinct_checked_native_states=len(snapshots),field_group_checks=sum(groups.values()),unbound_or_different=problems,
                first_problem=next(iter(problems),None),observed_card_invocations=casts,
                mechanisms=mechanics(journal,[dict(index=r['index'],status='public_action') for r in result['rows'] if r['status']=='executed']),
                representation_only=[dict(index=r['index'],phase=k,fields=r[k]) for r in result['rows'] for k in ('before','after') if r.get(k) and set(r[k])=={'page'}],
                passing_in_measured_scope=reached and not problems,
                measurement_limits=['The independent capture exposes a draw-pile multiset; the next hidden card is not directly measured here.',
                                    'Hit rates describe these states, fields and actually encountered mechanics.'],
                rows=result['rows'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path)
    p.add_argument('--acceptance-manifest',type=Path);p.add_argument('--historical-edition')
    a=p.parse_args();start=read(a.folder/'START_INPUT.json')
    if a.historical_edition and a.acceptance_manifest:p.error('Choose one cohort')
    if not a.historical_edition and not a.acceptance_manifest:p.error('The formal simulator manifest is required')
    edition=a.historical_edition or validate_freeze(Path(start['freeze']),a.acceptance_manifest)
    if not (a.folder/'RESULT.json').exists():p.error('Original recording is not sealed')
    stamp=a.folder/'FIRST_COMPARISON.json'
    if not stamp.exists():write_json(stamp,dict(at=time.time(),original_result_sha256=digest(a.folder/'RESULT.json')))
    if read(stamp)['original_result_sha256']!=digest(a.folder/'RESULT.json'):raise ValueError('Original seal changed after first comparison')
    report=adjudicate(a.folder,edition,bool(a.historical_edition));write_json(a.folder/'COMPARISON.json',report)
    print(report['checked_original_inputs'],report['original_inputs'],report['first_problem'])
