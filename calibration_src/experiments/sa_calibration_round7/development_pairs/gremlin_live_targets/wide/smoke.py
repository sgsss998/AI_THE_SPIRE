"""Run the actual wide original input, reverse conversion and entity comparator on the seed prefix."""
from copy import deepcopy
from hashlib import sha256
import json
from silent_env.native_compare import verify_capture_record
from . import edition,compare,controls,physical
from .archive import HERE,campaign
from ..position import position
from ...following_combat.capture import replay,step,legal
from experiments.sa_calibration_round3.fresh import replay as view
from ....deep_state.historical_routes.current.build_paths.panache.wide import geometry

def run():
    src=campaign.read(position.MATCH/'followup/6585.json');prefix=campaign.read(position.HERE/'NATURAL.json')['actions']
    e,s,f=replay(edition,src['job'],prefix);reference=campaign.read(HERE/'ORIGINAL_RIGHTS.json');native,after=reference['rows']
    before_native=native['native'];after_native=after['native'];callback,=reference['callbacks'];cb=callback['data'];assert cb['target']['monster_position']['index']==4 and cb['target']['status']=='matched_by_object_identity' and cb['hand_position']['index']==0
    def snap(row,seq):
        key='controlled-nine-original';raw=row['raw'];tag=raw['capture_alignment'];cid=tag['capture_id']
        original,=[r for r in reference['captures'] if r['data']['capture_id']==cid]
        digest=sha256(json.dumps(raw,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        bridge=dict(session=key,sequence=seq,raw=raw,raw_hash=digest)
        receipt=verify_capture_record(original,bridge_row=bridge,scope=dict(native_session=tag['native_session'],bridge_session=key,bridge_sequence=seq,native_after_sequence=0,native_through_sequence=tag['native_record_sequence']))
        assert receipt.evidence['exact_capture_binding'];view.NATIVE[key,seq]=receipt.payload
        return bridge
    before=snap(native,1);later=snap(after,2);raw=before['raw'];g=raw['game_state']
    with geometry.for_runtime(edition),geometry.using(edition.interface_signature()):
        menu=controls.inventory(raw)
        card_rights=native['card_rights'];assert card_rights['hand_uuids']==[c['uuid'] for c in g['combat_state']['hand']]
        assert set(menu.values())==set(card_rights['play'])|{'end'} and 'end' in native['commands']
        row=dict(index=377,aid=next(i for i,cmd in menu.items() if cmd==native['input']),command=native['input'],
                 legal=sorted(menu),before=before,after=later)
        code,detail=compare.methods.original_action(row,f,e);rev=compare.methods.model_to_original(code,row,f,e)
        assert code==30 and rev==native['input']=='play 1 4'
        report=compare.methods.inspect(f,e,row)
        assert not any(report[k] for k in ('missing','unbound','unmatched_model_actions')),report
        bridged={a:compare.methods.model_to_original(a,row,f,e) for a in legal(f)}
        assert len(set(bridged.values()))==len(bridged) and None not in bridged.values()
        for a,command in bridged.items():assert compare.methods.original_action(dict(row,command=command,aid=next(i for i,c in menu.items() if c==command)),f,e)[0]==a
        assert compare.methods.actual_seven(g) and compare.methods.coordinates.parse_command('play 1 8').target==8
        chk=compare.methods.make_comparator(edition.interface_signature().metadata())
        before_diffs=chk(e,f,before);entities=physical.enemy_rows(g,f,e);assert entities['matched'] and not {'enemies','gremlin_physical_roster'}&before_diffs.keys()
        guarded=deepcopy(before);guarded['raw']['game_state']['combat_state']['monsters'][2]['id']='Darkling'
        assert controls.original_action(dict(row,before=guarded),f,e)[0] is None
        cf=step(s,f,code);post=physical.enemy_rows(after['native'],cf,e);assert post['matched']
        assert post['indices']==[0,1,4,8] and not post['original'][2][-1]
        after_diffs=chk(e,cf,later);assert not {'enemies','gremlin_physical_roster'}&after_diffs.keys(),after_diffs
        poisoned=deepcopy(later);poisoned['raw']['game_state']['combat_state']['monsters'][1]['current_hp']-=1
        wrong=chk(e,cf,poisoned);assert 'gremlin_physical_roster' in wrong and 'enemies' in wrong
        revived=deepcopy(later);revived['raw']['game_state']['combat_state']['monsters'][2]['half_dead']=True
        assert 'gremlin_physical_roster' in chk(e,cf,revived)
        bad=revived['raw']['game_state'];left,right=compare.decoded(bad,cf,e);assert compare.canonical(bad,left)['incoming']!=right['incoming']
        raw_player=after['native']['combat_state']['player'];assert (raw_player['energy'],raw_player['block'],after['native']['current_hp'])==tuple(cf.state.vector[i] for i in (901,900,0))
        adjudicated=dict(after['native'],public_run_keys=view.NATIVE[later['session'],later['sequence']]['public_run_keys'])
        native_extra,model_extra=compare.decoded(adjudicated,cf,e);native_extra=compare.canonical(adjudicated,native_extra)
        assert len(native_extra['corpse_powers'])==len(model_extra['corpse_powers'])==1
    out=dict(signature=edition.interface_signature().state_sha256,dims=[len(f.state.vector),len(f.supported_actions)],
             seed=src['job']['seed'],prefix=len(prefix),source_damage=campaign.sha(HERE/'ORIGINAL_RIGHTS.json'),native_before=entities,
             native_after=post,original_can_use_commands=card_rights['play'],source_menu=menu,reverse_map=bridged,issued=rev,model_action=code,subset_checks=report,
             capture_fixture_different_fields=dict(before=sorted(before_diffs),after=sorted(after_diffs)),wrong_hp_detected=list(wrong),
             native_object_callback=cb['target'],original_card_callback_sequence=callback['seq'],bound_native_sequences=[r['seq'] for r in reference['captures']],post_action_block_energy_player_hp=[int(cf.state.vector[i]) for i in (900,901,0)],rejects_half_dead=True,rejects_foreign_historical_actor=True)
    campaign.write(HERE/'NINE_PAIR.json',out);print(code,rev,len(bridged),post['indices'],flush=True)
if __name__=='__main__':run()
