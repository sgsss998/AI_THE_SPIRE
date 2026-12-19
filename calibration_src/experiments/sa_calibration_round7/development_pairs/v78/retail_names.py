"""Resolve retail power IDs and monster phases against the independently captured game objects."""
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from types import SimpleNamespace
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign
from ...background_native import adjudicate as stock
from ...native_evidence import compare as reviewed
from ...ordinary_pairs.reward_inventory.map_return.integration import compare as previous

@lru_cache
def rules():
    evidence=dump(('potions.SpeedPotion','powers.LoseDexterityPower'))
    use=next(body for name,body in evidence['potions.SpeedPotion'].items() if name.startswith('use('))
    expire=evidence['powers.LoseDexterityPower']['atEndOfTurn(Z)V']
    assert all(any('NEW com.megacrit.cardcrawl.powers.'+name in line for line in use) for name in ('DexterityPower','LoseDexterityPower'))
    assert any('INEG' in line for line in expire) and any('RemoveSpecificPowerAction' in line for line in expire)
    return dict(original=RETAIL,apply=sha256('\n'.join(use).encode()).hexdigest(),expire=sha256('\n'.join(expire).encode()).hexdigest())

def identify(issue, snap, native, phases):
    if issue.get('kind')!='state':return None
    game=snap['raw']['game_state']
    combat=game.get('combat_state') or {}
    fields=issue.get('fields',{})
    name='all_player_powers'
    if set(fields)=={name} and combat:
        diff=fields[name]
        old=dict(diff['original'])
        dex=old.pop('dexloss',None)
        if type(dex) is not int or dex<=0 or 'losedexterity' in old:return None
        real=[p for p in combat['player']['powers'] if p['id']=='DexLoss']
        objs=[p for p in native['player']['powers'] if p['id']=='DexLoss']
        if (len(real)!=1 or len(objs)!=1 or real[0]['name']!='Dexterity Down' or real[0]['amount']!=dex
                or objs[0]['class']!='com.megacrit.cardcrawl.powers.LoseDexterityPower' or objs[0]['amount']!=dex
                or objs[0]['type']!='DEBUFF' or diff['model']!=dict(old,losedexterity=dex)):return None
        return dict(equivalence='DexLoss is LoseDexterityPower',power_amount=dex,retail_class=objs[0]['class'])
    name='all_living_monster_powers'
    if set(fields)!={name} or len(combat.get('monsters',[]))!=1 or len(native.get('monsters',[]))!=1:return None
    monster=combat['monsters'][0];obj=native['monsters'][0]
    phase=phases.get(snap['raw']['capture_alignment']['capture_id'])
    if (not phase or not phase['matched'] or phase['expected']!=1 or phase['encoded']!=1 or monster['id']!='Lagavulin'
            or obj['class']!='com.megacrit.cardcrawl.monsters.exordium.Lagavulin' or obj['id']!=monster['id']
            or not obj['hp'] or obj['hp']!=monster['current_hp'] or obj['is_dead'] or obj['is_dying'] or obj['escaped']
            or (monster['move_id'],monster['intent'],obj['intent'])!=(5,'SLEEP','SLEEP') or not obj['intent_visible']):return None
    actual={p['id'].lower():p['amount'] for p in monster['powers']}
    if set(actual)!={'metallicize','vulnerable'} or len(monster['powers'])!=2 or len(obj['powers'])!=2:return None
    classes={'Metallicize':'MetallicizePower','Vulnerable':'VulnerablePower'}
    if any(p['id'] not in classes or p['class']!='com.megacrit.cardcrawl.powers.'+classes[p['id']] for p in obj['powers']):return None
    if {p['id'].lower():p['amount'] for p in obj['powers']}!=actual:return None
    if fields[name]!={'original':[actual],'model':[dict(actual,asleep=1)]}:return None
    return dict(equivalence='sleep phase matches the live original monster',power_amounts=actual,
                original_move=monster['move_id'],encoded=phase['encoded'])

def adjudicate(folder,edition,dev=False):
    result=previous.adjudicate(folder,edition,dev)
    if not result['unbound_or_different']:return result
    data=stock.rows(folder/'ACTIONS.jsonl')
    logs=stock.read(folder/'RESULT.json')['native_logs']
    captures={entry['data']['capture_id']:entry['data']['pre'] for file in logs for entry in stock.rows(folder/file) if entry['kind']=='native_capture'}
    phases={phase['capture']:phase for phase in result['sleep_flag_comparisons']}
    unresolved=[];matched=[]
    for finding in result['unbound_or_different']:
        phase=finding.get('phase');i=finding.get('index',0)-1
        if phase not in ('before','after') or not 0<=i<len(data):
            unresolved.append(finding);continue
        snap=data[i][phase]
        capture=snap['raw']['capture_alignment']['capture_id']
        proof=identify(finding,snap,captures[capture],phases)
        if proof is None:
            unresolved.append(finding);continue
        # Confirm a genuine numeric error in the same named field would still fail.
        changed=deepcopy(finding)
        field=next(iter(changed['fields'].values()))['model']
        if isinstance(field,list):field[0]['vulnerable']+=1
        else:field['losedexterity']+=1
        assert identify(changed,snap,captures[capture],phases) is None
        matched.append(dict(index=i+1,phase=phase,capture=capture,**proof))
    return dict(result,previous_findings=result['unbound_or_different'],previous_first=result['first_problem'],
                verified_power_names_and_phases=matched,counterexample_checks=len(matched),original_speed_rules=rules(),
                unbound_or_different=unresolved,first_problem=unresolved[0] if unresolved else None,
                passing_in_measured_scope=not unresolved and result['naturally_replayed'] and result['checked_original_inputs']==result['original_inputs'])

run=bind(reviewed.run,adjudicate=adjudicate)
