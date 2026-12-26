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

def observed_sleep_marker(diff, game, capture):
    if not diff:
        return False
    monsters=game['combat_state']['monsters']
    if len(monsters)!=len(capture['monsters']):
        return False
    observed=[p for m,p in zip(monsters,capture['monsters'],strict=True)
              if m['current_hp']>0 and not m.get('is_gone')]
    old,new=diff['original'],diff['model']
    if len(observed)!=len(old) or len(old)!=len(new):
        return False
    expected=[]
    for status,monster,candidate in zip(old,observed,new,strict=True):
        shown_asleep=(monster['class']=='com.megacrit.cardcrawl.monsters.exordium.Lagavulin'
                     and monster.get('intent_visible') is True and monster.get('intent')=='SLEEP')
        if shown_asleep and candidate.get('asleep')==1 and 'asleep' not in status:
            expected.append(dict(status,asleep=1))
        else:
            expected.append(status)
    return expected==new


def adjudicate(folder,edition,dev=False,*,prefix=None,grid_branch=None,recorded_original=False):
    from .policy_replay import EDITION, PolicyReplay

    interface=importlib.import_module(edition)
    sig=geometry.signature(interface)
    policy = PolicyReplay(interface, recorded_original=recorded_original) if edition == EDITION else None
    if (prefix is not None or grid_branch is not None) and policy is None:
        raise ValueError("A development policy audit requires the current R7 model entry")
    if sig.actions==193:return base.adjudicate(folder,edition,dev)
    layout=getattr(interface,'geometry',None)
    if layout is not None:
        with layout.for_runtime(interface),layout.using(sig):
            return _paired(folder,edition,dev,policy=policy,prefix=prefix,grid_branch=grid_branch)
    with geometry.using(sig):
        return _paired(folder,edition,dev,policy=policy,prefix=prefix,grid_branch=grid_branch)


def _paired(folder,edition,dev=False,*,policy=None,prefix=None,grid_branch=None):
    from . import native_retail as retail
    from experiments.sa_calibration_round6.fresh.replay import mechanics
    from experiments.sa_calibration_round3.fresh import replay as view
    from ..background_native import automatic_end_turn,death_animation_display,draw_order,map_return_scope,original_visible_menu,presentation_review
    from ..background_native.hand_wire import upgrade_cancel_receipt
    from ..development_pairs.registered_combat_timing_and_retain.powers import equivalent as same_draw_power
    journal,calls,meta=check_original(folder,dev)
    original_inputs = len(journal)
    window = prefix is not None or grid_branch is not None
    source_branch = None
    if grid_branch is not None:
        from ..background_native.round2_receipts import review_branch
        journal, calls, source_branch = review_branch(grid_branch, journal, calls, meta)
    if prefix is not None:
        if not 1 <= prefix <= len(journal):
            raise ValueError("Development prefix is outside the recorded input range")
        journal = journal[:prefix]
    interface=importlib.import_module(edition)
    sig=interface.interface_signature().metadata()
    check=retail.make_comparator(sig)
    groups=Counter();model_groups=Counter();snapshots=set();casts=[];problems=[];equivalent_fields={};extra_casts={}
    for row in journal:
        snap=row['before']
        if row['wire_type']=='private_upgrade_cancel':
            receipt=upgrade_cancel_receipt(snap,row['after'])
            if receipt is None or row['command']!='key CANCEL' or row['aid']!=173 or row['grid_receipt']!=receipt:
                raise ValueError('Original upgrade cancellation is missing its physical receipt')
        native_legal=native_hand_actions(snap,view.NATIVE[snap['session'],snap['sequence']],row['legal'])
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
            extra_casts[row['index']]=hit
        physical=retail.coordinates.parse_command(row['command'])
        if physical and physical.kind=='play' and retail.actual_seven(snap['raw']['game_state']):
            # An actual original card call names the exact MonsterGroup object, independently of the command text.
            actual=[c.get('target') or {} for _,c in hit]
            if len(actual)!=1 or actual[0].get('status')!='matched_by_object_identity' or actual[0].get('monster_position',{}).get('index')!=physical.target:
                problems.append(dict(index=row['index'],kind='unbound_original_physical_target',command=row['command'],callbacks=actual))
    def compare(engine,frame,snap):
        if policy is not None:
            frame = policy.policy_frame(frame)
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
            extra.update(draw_order.compare(snap,capture,frame,engine))
        first_measurement = key not in snapshots
        if first_measurement:
            measured=set(view.original(snap))
            if original['screen_type']=='HAND_SELECT':measured.discard('hand_cost_playable_target')
            snapshots.add(key);groups.update(measured);groups.update(('terminal','won'));groups.update(extra.keys())
        differences=check(engine,frame,snap)
        if policy is not None:
            fields, mismatches = policy.compare(frame, snap, capture)
            if first_measurement:
                model_groups.update(fields)
            differences.update(mismatches)
        for label,(actual,model) in extra.items():
            if actual!=model:differences[label]=dict(original=actual,model=model)
        aliases={}
        if same_draw_power(differences.get('all_player_powers'),snap,frame):
            aliases['draw_next_turn_power_id']=differences.pop('all_player_powers')
        if original.get('combat_state') and observed_sleep_marker(
                differences.get('all_living_monster_powers'),original,capture):
            aliases['lagavulin_visible_sleep_marker']=differences.pop('all_living_monster_powers')
        if set(differences)=={'corpse_powers'}:
            animation=death_animation_display.equivalence(differences['corpse_powers'],original,capture,frame)
            if animation is not None:
                aliases['expired_corpse_status_display']=animation
                differences.pop('corpse_powers')
        rewards=differences.get('rewards')
        original_controls=capture['public_ui'].get('visible_controls_v1',{})
        if (rewards and original['screen_type']=='COMBAT_REWARD' and frame.page=='COMBAT_REWARD'
                and original_controls.get('reward_proceed_hidden') is False and frame.supported_actions[171]
                and rewards['model']==rewards['original']+[['UNKNOWN',[6,0,0,0,0,1]]]):
            aliases['separate_reward_continue_control']=differences.pop('rewards')
        if (original['screen_type']=='GAME_OVER' and frame.done and not any(frame.supported_actions)
                and not (set(differences)&{'resources','terminal','won'})):
            terminal_display={key:differences.pop(key) for key in ('incoming','enemy_intents','corpse_powers')
                              if key in differences}
            if terminal_display:
                aliases['terminal_enemy_display']=terminal_display
        if aliases:
            equivalent_fields[key]=dict(sequence=snap['sequence'],floor=original['floor'],fields=aliases)
        return differences
    previous_shop=None
    previous_shop_discard_only=False
    def inspect(frame, engine, row):
        nonlocal previous_shop, previous_shop_discard_only
        if policy is not None:
            frame = policy.policy_frame(frame)
        review=retail.inspect(frame,engine,row)
        snap=row['before']
        raw=snap['raw'];game=raw['game_state']
        capture=view.NATIVE[snap['session'],snap['sequence']]
        evidence=original_visible_menu.extract(raw,capture)
        if game['screen_type']=='REST' and game['room_phase']=='COMPLETE':
            evidence=original_visible_menu.completed_rest_evidence(row,capture) or evidence
        if game['screen_type']=='MAP' and game['screen_state'].get('boss_available'):
            evidence=original_visible_menu.entered_first_act_boss(row,capture) or evidence
        index=row['index']
        previous=journal[index-2] if index>1 else None
        if game['screen_type']=='SHOP_SCREEN' and row['command']=='leave':
            previous_shop=raw
            previous_shop_discard_only=bool(evidence and evidence.get('complete_screen')
                and original_visible_menu.discard_only_belt_complete(capture,evidence['actions'],evidence['domains']))
        if evidence and game['screen_type']=='MAP' and any(a['type']=='return' for a in evidence['actions']):
            discard_matched=False
            empty_reward_observed=False
            if previous:
                origin=previous['before']
                prior_game=origin['raw']['game_state']
                prior_capture=view.NATIVE[origin['session'],origin['sequence']]
                ui=prior_capture['public_ui']
                empty_reward_observed=(prior_capture['stable_decision'] and ui['kind']=='COMBAT_REWARD'
                    and ui['decision_boundary'] and ui['status']=='captured' and not ui['coverage_gaps']
                    and ui['fields'].get('has_taken_all') is True and ui['fields']['rewards']==[]
                    and prior_capture['public_run_keys']==capture['public_run_keys'])
                if any(a['type']=='potion_discard' for a in evidence['actions']):
                    if prior_game['screen_type']=='REST':
                        prior_evidence=original_visible_menu.completed_rest_evidence(previous,prior_capture)
                    elif prior_game['screen_type'] in ('COMBAT_REWARD','EVENT'):
                        prior_evidence=original_visible_menu.extract(origin['raw'],prior_capture)
                    else:
                        prior_evidence=None
                    if prior_evidence:
                        discard_matched=all(original_visible_menu.discard_only_belt_complete(c,e['actions'],e['domains'])
                                            for c,e in ((prior_capture,prior_evidence),(capture,evidence)))
            form=map_return_scope.presentation_only(previous,row,discard_control_matched=discard_matched,
                empty_reward_observed=empty_reward_observed)
            prize=original_visible_menu.ordinary_prize_target(previous,row,evidence)
            chest=map_return_scope.unopened_chest_return(previous,row)
            shop_discard_matched=(previous_shop_discard_only and
                original_visible_menu.discard_only_belt_complete(capture,evidence['actions'],evidence['domains']))
            shop_scope=map_return_scope.shop_return_scope(previous,row,previous_shop,
                discard_control_matched=shop_discard_matched)
            shop=shop_scope=='shop_with_remaining_choices'
            if shop_scope=='map_return_to_unaffordable_shop':
                form=shop_scope
            if not evidence['gaps']:
                if form:
                    evidence['complete_screen']=form
                elif prize:
                    evidence['complete_screen']='map_return_to_unclaimed_ordinary_prize'
                elif chest:
                    evidence['complete_screen']='map_return_to_unopened_chest'
                elif shop:
                    evidence['complete_screen']='map_return_to_actionable_shop'
            if prize or shop or chest:
                scope=('pending_prize' if prize else 'unopened_chest' if chest else 'shop_with_remaining_choices')
                review['map_return_scope']=scope
                if review.get('map_return_only_control'):
                    review['map_return_only_control']=False
                    review['missing'].append(dict(retail_action=176,model_action=176,evidence=review['map_return_scope']))
                if prize and policy is not None:
                    review['reward_return_binding']=policy.compare_reward_return(frame,prize)
            elif form:
                review['map_return_scope']=form
            elif not evidence.get('complete_screen'):
                evidence['disputed_domains']=sorted(set(evidence.get('disputed_domains', ()))|{'return'})
                review['map_return_scope']='unverified_underlying_room'
        if evidence is not None:
            review['independent_visible_menu']=original_visible_menu.compare_candidate(
                evidence,row,frame,engine,retail.original_action)
        return review
    result,_=retail.wall.retail_replay(journal,calls,seed=meta['seed'],session_factory=interface.make_session,
        engine_factory=interface.make_engine,compare_frame=compare,map_input=retail.original_action,inspect_before=inspect,
        policy=policy)
    acknowledgements=presentation_review.acknowledgements(journal,result['rows'])
    action_coverage=original_visible_menu.coverage(journal,view.NATIVE,result['rows'],acknowledgements)
    automatic=[]
    paired={r['index']:r for r in result['rows']}
    for index,callbacks in extra_casts.items():
        receipt=automatic_end_turn.receipt(journal[index-1],callbacks,paired.get(index,{}))
        if receipt is not None:
            automatic.append(receipt)
        else:
            problems.append(dict(index=index,kind='additional_native_cast_needs_binding',callbacks=[n for n,_ in callbacks]))
    if policy is not None:
        from .policy_replay import grid_dispatch
    for row in result['rows']:
        review=row['action_review']
        reward_return=review.get('reward_return_binding')
        if reward_return and 176 in row['offered']:
            if not reward_return['same_object']:
                problems.append(dict(index=row['index'], phase='before', kind='wrong_action_object',
                                     field='reward_return_object', original=reward_return['original'],
                                     model=reward_return['model']))
            if not reward_return['same_state']:
                problems.append(dict(index=row['index'], phase='before', kind='state',
                                     fields=dict(map_pending_rewards=dict(original=reward_return['original']['rewards'],
                                                                          model=reward_return['model_rewards']))))
        if policy is not None:
            original = journal[row['index']-1]
            snap = original['before']
            proof = grid_dispatch(original,row,view.NATIVE[snap['session'],snap['sequence']])
            if proof:
                row['model_object_check'] = proof
                if not proof['matches']:
                    problems.append(dict(index=row['index'],phase='dispatch',kind='wrong_action_object',**proof))
        if row['index'] in acknowledgements:
            continue
        for kind in ('missing','unbound','unmatched_model_actions'):
            if review[kind]:problems.append(dict(index=row['index'],kind=kind,evidence=review[kind]))
    replay_rows = result['rows']
    for pos, row in enumerate(replay_rows):
        for phase in ('before','after'):
            subst={key:value for key,value in row.get(phase,{}).items() if key!='page'}
            if policy is not None and phase == 'after' and pos + 1 < len(replay_rows):
                following = replay_rows[pos + 1]
                if (row.get('model_after_frame') == following.get('model_before_frame')
                        and row['original_after_hash'] == following['original_before_hash']):
                    subst = {key: value for key, value in subst.items() if following['before'].get(key) != value}
            if subst:problems.append(dict(index=row['index'],phase=phase,kind='state',fields=subst))

    if result['stop']:problems.append(dict(kind='replay_stopped',**result['stop']))
    problems.sort(key=lambda r:(r['index'],{'before':0,'after':2}.get(r.get('phase'),1)))
    causes={'state':'State or transition differs. Rule vs RNG cause requires an independent counterexample.',
            'unbound':'Native-to-model object binding lacks evidence.',
            'missing':'An original action has no executable public model option.',
            'wrong_action_object':'The model binds the action to a different object than the original.',
            'unmatched_model_actions':'The model offers an action not yet bound to original evidence.',
            'replay_stopped':'See operation, public mask and real object identities.'}
    for item in problems:item['diagnosis']=causes.get(item['kind'],'Additional native callback needs physical binding.')

    reached=result['completed_inputs']==len(journal)
    report = dict(**meta,edition=edition,signature=sig,checked_original_inputs=result['completed_inputs'],original_inputs=original_inputs,
                naturally_replayed=not window and reached and not result['stop'],measured_fields=dict(sorted(groups.items())),
                distinct_checked_native_states=len(snapshots),field_group_checks=sum(groups.values()),unbound_or_different=problems,
                first_problem=next(iter(problems),None),observed_card_invocations=casts,
                verified_automatic_end_turn=automatic,
                mechanisms=mechanics(journal,[dict(index=r['index'],status='public_action') for r in result['rows'] if r['status']=='executed']),
                original_action_coverage=action_coverage,
                presentation_ack_indices=acknowledgements,
                representation_only=[dict(index=r['index'],phase=k,fields=r[k]) for r in result['rows'] for k in ('before','after') if r.get(k) and set(r[k])=={'page'}],
                passing_in_measured_scope=reached and not problems,
                measurement_limits=['Ordered draw states are compared only when the independent observer supplies the physical pile.',
                                    'Hit rates describe these states, fields and actually encountered mechanics.'],
                equivalent_state_fields=list(equivalent_fields.values()),rows=result['rows'])
    if window:
        report.update(development_prefix_inputs=len(journal), original_branch=source_branch)
    if policy is not None:
        report['model_input'] = dict(frames=policy.observations, strategy_reads=['observation', 'action_mask'],
                                    source_field_checks=dict(model_groups),
                                    action_coverage_is_complete=action_coverage['complete'],
                                    action_dispatch_recorded=True,
                                    comparison_status="different" if problems else "checked_fields_match")
    return report


def main(argv=None):
    import argparse,time
    from pathlib import Path
    from ..background_native.adjudicate import read,write_json,digest,validate_freeze
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path)
    cohort=p.add_mutually_exclusive_group(required=True)
    cohort.add_argument('--acceptance-manifest',type=Path)
    cohort.add_argument('--historical-edition')
    cohort.add_argument('--development-edition')
    p.add_argument('--prefix',type=int)
    p.add_argument('--grid-branch',type=Path)
    p.add_argument('--output',type=Path)
    a=p.parse_args(argv);start=read(a.folder/'START_INPUT.json')
    if (a.prefix is not None or a.grid_branch is not None) and not (a.development_edition and a.output):
        p.error('Original prefixes and branch receipts require a development edition and separate output')
    if a.development_edition and not a.output:
        p.error('A development replay needs a separate output path')
    edition=a.development_edition or a.historical_edition or validate_freeze(Path(start['freeze']),a.acceptance_manifest)
    if not (a.folder/'RESULT.json').exists():p.error('Original recording is not sealed')
    if not a.development_edition:
        stamp=a.folder/'FIRST_COMPARISON.json'
        if not stamp.exists():write_json(stamp,dict(at=time.time(),original_result_sha256=digest(a.folder/'RESULT.json')))
        if read(stamp)['original_result_sha256']!=digest(a.folder/'RESULT.json'):
            raise ValueError('Original seal changed after first comparison')
    report=adjudicate(a.folder,edition,bool(a.historical_edition),prefix=a.prefix,grid_branch=a.grid_branch,
                      recorded_original=a.acceptance_manifest is not None)
    write_json(a.output or a.folder/'COMPARISON.json',report)
    print(report['checked_original_inputs'],report['original_inputs'],report['first_problem'])
    return int(not report['passing_in_measured_scope']) if 'model_input' in report else 0


if __name__=='__main__':
    raise SystemExit(main())
