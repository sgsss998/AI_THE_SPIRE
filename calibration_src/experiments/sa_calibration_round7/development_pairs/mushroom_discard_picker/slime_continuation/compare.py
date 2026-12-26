"""Use the verified retail capture and both directions of the public action mapping at the live split."""
import gzip
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..from_neow import grid
from ..from_neow.plan import HERE as PREVIOUS
from .plan import HERE,source,edition,replay,step,legal,campaign
from ...combined_hand_and_sear import native_compare
from ...incense_elite_reward import original_fields
from ....double_split import coordinates
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
from experiments.sa_calibration_round3.death.split import split_markers
from experiments.sa_calibration_round3.fresh import replay as view
from verify.lightspeed_adapter import monster_id


def actors(game):
    return [dict(id=m['id'],hp=m['current_hp'],max_hp=m['max_hp'],block=m['block'],gone=m['is_gone'],
                 intent=m['intent'],damage=m.get('move_adjusted_damage'),hits=m.get('move_hits'),
                 powers={v['id']:v['amount'] for v in m['powers']}) for m in game['combat_state']['monsters']]


def actor_pairs(game,frame,engine):
    actors=game['combat_state']['monsters'];markers=split_markers(frame.state.vector)
    names=engine._source._backend.MONSTER_NAMES
    model=[frame.state.vector[993+52*i:1045+52*i] for i in range(5)]
    assert len(actors)==5 and all(m['current_hp']>0 and not m['is_gone'] for m in (actors[0],actors[2],actors[4]))
    out=[]
    for i,(real,row) in enumerate(zip(actors,model,strict=True)):
        alive=real['current_hp']>0 and not real['is_gone'];original_id=view.norm(real['id'])
        sim_id=view.norm(monster_id(names[int(row[0])-1]))
        assert (original_id,real['current_hp'],real['max_hp'],real['block'],alive)==(sim_id,*map(int,row[1:4]),bool(row[6]))
        if not alive:continue
        pair=powers(real['powers'],row,0,'monsters')
        if markers[i]:pair['model']['split']=-1
        out.append(dict(position=i,id=real['id'],hp=real['current_hp'],block=real['block'],split_marker=markers[i],
                        status_real=pair['original'],status_model=pair['model'],status_equal=pair['original']==pair['model']))
    return out


def forecast_by_slot(game,frame):
    """Only an announced attack contributes to prospective damage at a living decision."""
    native=[];model=[]
    for i,m in enumerate(game['combat_state']['monsters']):
        attack='ATTACK' in m['intent'] and m['current_hp']>0 and not m['is_gone']
        native.append([m['move_adjusted_damage'],m.get('move_hits',1)] if attack else [0,0])
        model.append(list(map(int,frame.state.vector[1001+52*i:1003+52*i])))
    return native,model


def run():
    c=source.campaign;plan=c.read(HERE/'PLAN.json');result=c.read(HERE/'ELITE_NATURAL.json')
    assert result['simulation_prefix']==c.sha(HERE/'PLAN.json')
    bind(original_fields.run,edition=edition)(HERE,'PLAN.json')
    journal=original_fields.readlines(HERE/'ELITE_NATURAL_ACTIONS.jsonl.gz')
    previous=original_fields.readlines(PREVIOUS/'bound_grid/ELITE_NATURAL_ACTIONS.jsonl.gz')
    assert journal[-1]['after']==result['terminal'] and len(journal)==len(plan['rows'])==321
    assert result['complete_registered_route'] and result['status']=='natural_terminal'
    assert [r['command'] for r in journal[:280]]==[r['command'] for r in previous[:280]]
    assert [r['command'] for r in journal[280:312]]==[r['command'] for r in previous[281:313]]
    assert journal[312]['command']==previous[280]['command']=='potion use 0'
    both=[r['before']['raw']['game_state'] for r in (journal[314],previous[314])]
    assert actors(both[0])==actors(both[1]) and both[0]['current_hp']==both[1]['current_hp']==7
    assert [g['combat_state']['player']['block'] for g in both]==[7,5]
    assert journal[314]['command']==previous[314]['command']=='end'
    assert journal[314]['after']['raw']['game_state']['current_hp']==2
    obs=json.load(gzip.open(HERE/'CONTROL_CANDIDATES.json.gz','rt'))
    assert len(obs)==len(journal)
    fields=c.read(HERE/'ELITE_FIELDS.json')
    notes={d['after_actions']:d['fields'] for d in fields['differences']}
    decisions=[];attacks=[]
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        e,s,f=replay(edition,plan['job'],[r['action'] for r in plan['rows'][:315]])
        for index,row in enumerate(journal[315:],315):
            g=row['before']['raw']['game_state'];post=row['after']['raw']['game_state'];op=row['command']
            roster=actors(g);after=actors(post);current=obs[index]
            assert current['packet']==row['before']['raw_hash']
            pairs=actor_pairs(g,f,e)
            if g['screen_type']=='NONE':
                snap=row['before']
                captured=view.NATIVE[snap['session'],snap['sequence']]
                measured,model=native_compare.decoded(dict(g,public_run_keys=captured['public_run_keys']),f,e)
                direct=forecast_by_slot(g,f)
                available={};mapped=[]
                for aid,cmd in current['commands']:
                    canonical,proof=grid.original_action(dict(row,aid=aid,command=cmd),f,e,native_compare.original_action)
                    if canonical is None:raise ValueError((index,aid,cmd,proof))
                    available[cmd]=canonical
                    # Use the physical target index in the original command.
                    addr=coordinates.parse_command(cmd)
                    if addr is not None:
                        assert not roster[addr.target]['gone'] and roster[addr.target]['hp']>0
                        reverse=native_compare.model_to_original(canonical,row,f,e)
                        assert reverse==cmd,(canonical,cmd,reverse)
                        mapped.append(dict(action=canonical,command=cmd,position=addr.target,actor=roster[addr.target]['id']))
                assert set(available.values())==set(legal(f)),(index,available,legal(f))
                assert len(available)==len(set(available.values()))
                decisions.append(dict(after_actions=index,roster=roster,verified_physical_rows=pairs,menu=available,public_target_bindings=mapped,
                    forecast_original=measured['incoming'],forecast_model=model['incoming'],raw_differences=notes.get(index,{}),
                    direct_telegraph_by_physical_slot=direct,health=g['current_hp'],turn=g['combat_state']['turn']))
            address=coordinates.parse_command(op)
            if address is not None:
                pos=address.target
                assert post['screen_type'] in ('NONE','HAND_SELECT')
                change=[i for i,(one,two) in enumerate(zip(roster,after,strict=True)) if one['hp']!=two['hp']]
                assert change==[pos],(index,pos,change,op)
                attacks.append(dict(after_actions=index+1,command=op,slot=pos,actor=roster[pos]['id'],
                                    hp_before=roster[pos]['hp'],hp_after=after[pos]['hp']))
            f=step(s,f,plan['rows'][index]['action'])
        assert f.done and f.state.vector[0]==0
    assert [a['slot'] for a in attacks]==[0,2,4]
    out=dict(seed=plan['seed'],signature=edition.interface_signature().state_sha256,native=c.sha(HERE/'ELITE_NATURAL.json'),
        previous_native=c.sha(PREVIOUS/'bound_grid/ELITE_NATURAL.json'),changed_input='same potion delayed',
        prior_before_split=actors(both[1]),before_split=actors(both[0]),blocks=[5,7],before_hp=7,after_hp=[0,2],
        split_living_decisions=decisions,original_targets_hit=attacks,terminal_step=len(journal),
        prior_end=previous[-1]['after']['raw']['game_state']['screen_type'],new_end=result['terminal_screen'],
        measured_field_groups=fields['group_checks'],raw_differences=notes.get(len(journal),{}))
    c.write(HERE/'SURVIVAL.json',out)
    print('live forecasts',[(r['after_actions'],r['forecast_original'],r['forecast_model']) for r in decisions],
          'actual targets',attacks,flush=True)


if __name__=='__main__':run()
