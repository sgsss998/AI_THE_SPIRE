"""Independent original replay retaining the existing frozen-capture, timestamp and receipt checks."""
from collections import Counter
import importlib
from ..background_native import adjudicate as base,hand_replay,potion_identity
from . import geometry
def check_original(folder,dev):
    rows,calls,meta=base.check_original(folder,dev)
    seen=Counter()
    return [dict(r,before=potion_identity.canonical(r['before'],seen),after=potion_identity.canonical(r['after'],seen)) for r in rows],calls,meta
native_hand_actions=hand_replay.hand_actions
canonical_power_names=base.canonical_power_names
def adjudicate(folder,edition,dev=False):
    sig=geometry.signature(importlib.import_module(edition))
    if sig.actions==193:return base.adjudicate(folder,edition,dev)
    with geometry.using(sig):return _paired(folder,edition,dev)
def _paired(folder,edition,dev=False):
    from . import native_retail as retail
    from experiments.sa_calibration_round6.fresh.replay import mechanics
    from experiments.sa_calibration_round3.fresh import replay as view
    journal,calls,meta=check_original(folder,dev)
    interface=importlib.import_module(edition)
    sig=interface.interface_signature().metadata()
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
        physical=retail.coordinates.parse_command(row['command'])
        if physical and physical.kind=='play' and retail.actual_seven(snap['raw']['game_state']):
            # An actual original card call names the exact MonsterGroup object, independently of the command text.
            actual=[c.get('target') or {} for _,c in hit]
            if len(actual)!=1 or actual[0].get('status')!='matched_by_object_identity' or actual[0].get('monster_position',{}).get('index')!=physical.target:
                problems.append(dict(index=row['index'],kind='unbound_original_physical_target',command=row['command'],callbacks=actual))
    def compare(engine,frame,snap):
        key=snap['session'],snap['sequence']
        extra={}
        original=dict(snap['raw']['game_state'])
        capture=view.NATIVE[key]
        original['public_run_keys']=capture['public_run_keys']
        if original.get('combat_state') and frame.state.vector[7]:
            from .native_retail import decoded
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
    import argparse,time
    from pathlib import Path
    from ..background_native.adjudicate import read,write_json,digest,validate_freeze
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
