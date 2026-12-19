"""Resolve only the verified Draw Card label, preserving every other discrepancy in the original comparison."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from ...background_native import offscreen_probe as retail
from ..registered_joint_boundaries import campaign,edition

HERE=Path(__file__).resolve().parent
def rules():
    jar=retail.R6/'game/desktop-1.0.jar'
    if retail.digest(jar)!=retail.RETAIL:
        raise ValueError('Wrong original rules')
    with TemporaryDirectory() as t:
        java,props,classpath=retail.compile_sources(Path(t),HERE/'PowerNames.java')
        output=subprocess.check_output([java,*props,'-cp',classpath,'PowerNames'],text=True)
    signals={tuple(line.split('\t')) for line in output.splitlines()}
    assert ('ID','Draw Card') in signals
    assert any(owner=='Predator.use' and typ.endswith('.DrawCardNextTurnPower') for owner,typ in signals)
    assert any(owner.startswith('DrawCardNextTurnPower.') and typ.endswith('.DrawCardAction') for owner,typ in signals)
    backend=retail.ROOT/'vendor/sts_lightspeed/src/combat'
    battle=(backend/'BattleContext.cpp').read_text()
    player=(backend/'Player.cpp').read_text()
    assert 'Actions::BuffPlayer<PS::DRAW_CARD_NEXT_TURN>(2)' in battle.split('case CardId::PREDATOR:')[1].split('break;')[0]
    assert 'Actions::DrawCards(getStatus<PS::DRAW_CARD_NEXT_TURN>())' in player
    return dict(original=retail.RETAIL, symbols=sorted(signals),
                inspector=retail.digest(HERE/'PowerNames.java'),
                model_inputs={n:retail.digest(backend/n) for n in ('BattleContext.cpp','Player.cpp')})

def run():
    folder=campaign.files.HERE/'background_native/development/random11/recording'
    cap=campaign.files.read(folder/'RESULT.json')
    saved=campaign.files.read(folder/'AUTOSAVE_SEED.json')
    assert cap['status']=='natural_terminal' and not saved['seed_set'] and cap['seed']==saved['seed']
    original=campaign.files.sha(folder/'ACTIONS.jsonl')
    path=HERE.parent/'registered_joint_boundaries/originals/11.json.gz'
    result=json.loads(gzip.decompress(path.read_bytes()))
    assert original==result['journal_sha256'] and result['signature']==edition.interface_signature().metadata()
    rows=[json.loads(line) for line in (folder/'ACTIONS.jsonl').read_text().splitlines()]
    assert result['checked_original_inputs']==result['original_inputs']==len(rows)
    proof=rules()
    bound=[];remaining=[]
    for problem in result['unbound_or_different']:
        fields=dict(problem.get('fields',{}))
        found=fields.get('all_player_powers')
        if found and 'drawcardnextturn' in found['model'] and 'drawcard' not in found['model']:
            raw=rows[problem['index']-1][problem['phase']]['raw']['game_state']['combat_state']
            powers=[p['amount'] for p in raw['player']['powers'] if p['id']=='Draw Card']
            model={('drawcard' if k=='drawcardnextturn' else k):v for k,v in found['model'].items()}
            if powers==[found['model']['drawcardnextturn']] and model==found['original']:
                bound.append(dict(index=problem['index'],phase=problem['phase'],amount=powers[0]))
                del fields['all_player_powers']
        if fields or problem['kind']!='state':
            remaining.append(dict(problem,fields=fields))
    matched=[]
    for r in rows:
        if r['command']!='end':continue
        before=r['before']['raw']['game_state'].get('combat_state') or {}
        after=r['after']['raw']['game_state'].get('combat_state') or {}
        extra=[p['amount'] for p in before.get('player',{}).get('powers',[]) if p['id']=='Draw Card']
        if extra and after:
            matched.append(dict(index=r['index'],extra=extra,hand_after=[c['id'] for c in after['hand']],
                                draw_power_after=[p['amount'] for p in after['player']['powers'] if p['id']=='Draw Card']))
    facts=dict(signature=edition.interface_signature().state_sha256,source=original,compared_archive=retail.digest(path),
               seed=result['seed'],original_seed_signed=cap['seed'],seed_set=saved['seed_set'],rules=proof,
               original_decisions=len(rows),native_to_model=result['checked_original_inputs'],matched_ends=result['terminal_pairs'],
               distinct_states=result['distinct_checked_native_states'],field_checks=result['field_group_checks'],
               verified_labels=bound,turns_with_extra_draw=matched,raw_difference_count=len(result['unbound_or_different']),
               residual=remaining,first_remaining=remaining[0] if remaining else None)
    campaign.files.write(HERE/'RESULT.json',facts)
    print(len(bound),len(remaining),facts['first_remaining']['index'] if remaining else None,flush=True)
if __name__=='__main__':run()
