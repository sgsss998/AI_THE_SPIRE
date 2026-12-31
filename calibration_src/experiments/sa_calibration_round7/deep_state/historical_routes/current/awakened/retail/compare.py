"""Replay a recorded retail fight. Only the boss-door acknowledgment is coalesced."""
import gzip
import json
import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.sa_calibration_round7.deep.entry import prepared
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from experiments.sa_calibration_round7.boss_receipts import decoded
from experiments.sa_calibration_round7.background_native.adjudicate import canonical_power_names
from experiments.sa_calibration_round7.deep_state.historical_routes.current.automaton.verify import step
from experiments.sa_calibration_round7.deep_state.historical_routes.current.first import write
from experiments.sa_calibration_round7.background_native.offscreen_probe import RETAIL,digest
from . import candidate,rebirth

HERE=Path(__file__).resolve().parent
GROUPS=('resources','turn_energy_block','deck','enemies','enemy_intents','incoming','hand','pile_counts','relics','potions',
        'draw_multiset','discard_multiset','exhaust_multiset','all_player_powers','all_living_monster_powers','corpse_powers','playable_card_target_pairs')

def paired(game,msg,f,e):
    game=dict(game,public_run_keys=dict(ruby=False,emerald=False,sapphire=False))
    combat=game['combat_state'];monsters=combat['monsters']
    native,model=decoded(game,f,e);native=canonical_power_names(game,native)
    raw=[];leader=None
    for label,live in (('all_living_monster_powers',True),('corpse_powers',False)):
        physical=[m for m in monsters if (m['current_hp']>0 and not m.get('is_gone'))==live]
        for m,p,q in zip(physical,native[label],model[label],strict=True):
            if m['id']!='AwakenedOne':continue
            raw.append(dict(native=p.copy(),model=q.copy()))
            # Only this boss's phase-two flag is an encounter rule. It is absent
            # from the retail powers displayed on a monster; preserve and check it separately.
            leader=[m['current_hp']>0 and not m['half_dead'] and not any(z['id']=='Unawakened' for z in m['powers']),bool(q.pop('minionleader',0))]
            if 'regenerate' in p:p['regeneration']=p.pop('regenerate')
            if rebirth.unawakened(f):q['unawakened']=-1
    fields={name:[native[name],model[name]] for name in GROUPS}
    n=len(monsters)
    v=f.state.vector
    fields['untargetable']=[[m['current_hp']<=0 or m['half_dead'] or m['is_gone'] for m in monsters],[not bool(v[993+52*i+6]) for i in range(n)]]
    fields['awaiting_rebirth']=[[m['half_dead'] for m in monsters],[bool(v[993+52*i+5]) for i in range(n)]]
    fields['end_turn']=['end' in msg['available_commands'],bool(f.supported_actions[170])]
    if leader is not None:fields['true_death_releases_cultists']=leader
    return fields,raw

def run(runtime=candidate,output='RESULT.json',case='gate'):
    assert case in ('gate','survivor');folder=HERE/case;source=folder/'VANILLA.json.gz';trace=json.loads(gzip.decompress(source.read_bytes()))['rows'];steps=[]
    with TemporaryDirectory() as tmp:
        hook=build(tmp,HERE/'entry.cpp','_r7_awakened_controlled_entry')
        e,s,f=prepared(runtime,35,hook.prepare);f=step(s,f,110)
        for k,record in enumerate(trace):
            msg=record['snapshot'];game=msg['game_state'];op=record['command'];legal=[i for i,x in enumerate(f.supported_actions) if x]
            if op=='proceed':
                # Preserve the real UI input. It crosses no game decision: the next
                # saved retail state is compared independently to the current simulator state.
                assert k==len(trace)-2 and game['screen_type']=='COMPLETE' and 'proceed' in msg['available_commands']
                steps.append(dict(step=k,original_command=op,presentation='The retail client displays the cleared boss room before the next boss.',fields={},differing=[]));continue
            fields,raw=paired(game,msg,f,e)
            row=dict(step=k,original_command=op,page=f.page,buttons=legal,gaps=f.action_gaps,fields=fields,retail_and_raw_model_powers=raw,
                     differing=[name for name,(x,y) in fields.items() if x!=y]);steps.append(row)
            if op is None:break
            parts=op.split();a=170 if parts==['end'] else (int(parts[2])+1)*10+int(parts[1])-1
            row['bound_action']=a
            if a not in legal:break
            f=step(s,f,a)
    doc=dict(original_jar=RETAIL,original_archive_sha256=digest(source),edition=runtime.__name__,interface=runtime.interface_signature().metadata(),
             controls=dict(seed=35,floor=50,act=3,ascension=20,actor='Silent',hp=66,gold=99,deck='10 unupgraded Ritual Daggers, each misc 400',starting_relic='Ring of the Snake',first_boss='Awakened One',second_boss='Donu and Deca'),
             original_inputs=len(trace)-1,original_combat_inputs=len(trace)-2,original_acknowledgments=1,checked_positions=sum(bool(r['fields']) for r in steps),
             combat_inputs_taken=sum('bound_action' in r and r['bound_action'] in r['buttons'] for r in steps),
             reached_second_boss=steps[-1]['step']==len(trace)-1,field_group_comparisons=sum(len(r['fields']) for r in steps),differing_field_groups=sum(len(r['differing']) for r in steps),steps=steps)
    write(folder/output,doc)
    print([(r['step'],r.get('gaps'),r['differing']) for r in steps],flush=True)
    return doc
if __name__=='__main__':run(import_module(sys.argv[1]) if len(sys.argv)>1 else candidate,sys.argv[2] if len(sys.argv)>2 else 'RESULT.json',sys.argv[3] if len(sys.argv)>3 else 'gate')
