"""Drive the original replay from Neow until the first independently observable difference."""
import json

def respond(exchange,plan,stop):
    from experiments.sa_calibration_round7.background_native.adjudicate import bind_native
    from experiments.sa_calibration_round7.development_pairs.following_combat.capture import step
    from importlib import import_module
    from . import grid
    edition=import_module(plan.get('edition','experiments.sa_calibration_round7.development_pairs.library_egg_belt.edition'))
    from experiments.sa_calibration_round7.development_pairs.combined_hand_and_sear import native_compare,campaign as runner
    job=plan['job'];rnd=job['process_rng']
    engine=edition.make_engine(process_words=rnd['initial_words'],purchase_sound=rnd['shop_pitch'])
    session=edition.make_session(engine);frame=session.reset(job['seed'])
    index=0;dispatched=False
    def finish(status,**fields):
        return dict(status=status,matched_actions=index,**fields)
    def choose(snapshot,legal,commands):
        nonlocal index,frame,dispatched
        if dispatched:
            frame=step(session,frame,plan['rows'][index]['action']);index+=1;dispatched=False
        out=exchange.parent
        key=(snapshot['session'],snapshot['sequence'])
        launch=json.loads((out/'START_INPUT.json').read_bytes())['launch_id']
        bind_native([dict(before=snapshot,after=snapshot)],{key:snapshot},list((out/'native_oracle').rglob('native_oracle.jsonl')),launch)
        g=snapshot['raw']['game_state']
        actual=dict(floor=g['floor'],hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],
            deck=[[c['id'],c['upgrades']] for c in g['deck']],belt=[p['id'] for p in g['potions']],held=[r['id'] for r in g['relics']])
        expected=(plan['rows'][index]['before'] if index<len(plan['rows']) else plan['rows'][-1]['after'])
        diff={k:dict(model=expected[k],original=v) for k,v in actual.items() if expected[k]!=v}
        if diff:return finish('first_original_difference',fields=diff,screen=g['screen_type'],options=g.get('choice_list',[]))
        if index==len(plan['rows']):
            return finish(plan.get('completion','original_elite_reached'),screen=g['screen_type'],offers=g.get('screen_state',{}))
        a=plan['rows'][index]['action']
        candidates=[]
        mapped_snapshot=snapshot
        if g['screen_type']=='SHOP_SCREEN' and 'choice_list' not in g and 'choose' not in snapshot['raw']['available_commands']:
            # The original omits this optional empty list when nothing is affordable.
            mapped_snapshot=dict(snapshot,raw=dict(snapshot['raw'],game_state=dict(g,choice_list=[])))
        row=dict(index=index+1,before=mapped_snapshot,legal=legal,wire_type='communication_command')
        for native,command in commands:
            if command.split()[0] not in snapshot['raw']['available_commands']:continue
            try:
                mapped,_=grid.original_action(dict(row,aid=native,command=command),frame,engine,native_compare.original_action)
            except (KeyError,ValueError,AssertionError,IndexError):continue
            if mapped==a:candidates.append((native,command))
        if len(candidates)!=1:
            return finish('unbound_original_control',screen=g['screen_type'],options=g.get('choice_list',[]),
                model_action=a,native_candidates=candidates,available=legal)
        n,command=candidates[0];dispatched=True
        return dict(aid=n,command=command)
    with runner.geometry.for_runtime(edition),runner.geometry.using(edition.interface_signature()):
        for j in range(len(plan['rows'])+1):
            req=exchange/f'request-{j}'
            while not req.exists():
                if stop.wait(.03):return
            item=json.loads(req.read_bytes())
            out=choose(item['snapshot'],item['legal'],item['commands'])
            path=exchange/f'response-{j}';tmp=path.with_suffix('.partial')
            tmp.write_text(json.dumps(out));tmp.replace(path)
            if 'status' in out:return
