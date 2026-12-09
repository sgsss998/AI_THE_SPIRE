"""Explain semantic aliases while retaining every stale, missing or wrongly encoded physical field."""
from collections import Counter
import json
import sys
from functools import lru_cache
from . import compare
from .. import arena, cultist_blast
from ....deep_state.natural import run as natural


@lru_cache(maxsize=1)
def ordinary_pincer():
    record=json.loads((arena.HERE/'native_click/RESULT.json').read_bytes())
    assert record['policy_inputs']==63 and record['ending']['won']
    return {r['step']:r for r in record['rows_with_different_visible_powers']}


def field_status(point, game, vector):
    name = point['field']
    native = point['original']; sim = point['model']
    if name == 'incoming':
        return 'incorrect_visible_Darkling_hit_count'
    if name == 'corpse_powers':
        dead = [m for m in game['combat_state']['monsters'] if m['current_hp'] <= 0 or m.get('is_gone')]
        if len(dead) == len(native) == len(sim) and all(a == b or m['is_gone'] and not m['half_dead'] and not m['powers'] and not a and b for m,a,b in zip(dead,native,sim,strict=True)):
            return 'stale_public_powers_after_death'
    if name == 'rewards':
        fixed = []
        for payment in game['screen_state']['rewards']:
            potion = payment.get('potion', {})
            if (potion.get('id'), potion.get('name')) == ('SteroidPotion', 'Flex Potion'):
                fixed.append('flexpotion')
            else:
                fixed.append(None)
        actual = [[k, alias if alias is not None else value] for (k,value),alias in zip(native,fixed,strict=True)]
        return 'same_physical_potion_ID_and_display_name' if actual == sim else 'unresolved'
    if name != 'all_living_monster_powers':return 'unresolved'
    all_actors = game['combat_state']['monsters']
    living = [(i,m) for i,m in enumerate(all_actors) if m['current_hp']>0 and not m.get('is_gone')]
    pending = []; aliases = set()
    for (index,actor), source, projected in zip(living,native,sim,strict=True):
        a = dict(source); b = dict(projected); actor_id=actor['id']
        def rename(old, new, flag=False):
            if old in a:
                value=a.pop(old)
                assert not flag or value==-1
                a[new]=1 if flag else value
                aliases.add((actor_id,old,new))
        if actor_id=='Darkling':rename('lifelink','regrow',True)
        if actor_id=='Orb Walker':rename('genericstrengthuppower','genericstrengthup')
        if actor_id=='BronzeOrb':
            for flag in ('minion','stasis'):rename(flag,flag,True)
        if actor_id=='BronzeAutomaton' and b.get('minionleader')==1:
            b.pop('minionleader');aliases.add((actor_id,'leader derived from encounter','minionleader'))
        if actor_id=='AwakenedOne':
            rename('regenerate','regeneration')
            original_before_rebirth=a.pop('unawakened',None)==-1
            second_phase=b.pop('minionleader',0)==1
            if original_before_rebirth!=bool(b.get('curiosity',0)>0 and not second_phase):return 'unresolved'
            if second_phase==original_before_rebirth:return 'unresolved'
            aliases.add((actor_id,'unawakened','curiosity and phase-two leader flag'))
        if actor_id in ('SpireShield','SpireSpear') and len(living)==2:
            direction=int(vector[3151])
            assert direction in (1,2)
            if index+1!=direction:b['backattack']=1
            rename('backattack','backattack',True)
        if a!=b:pending.append((actor_id,a,b))
    if not pending:return 'same_monster_status_semantics_or_dedicated_facing'
    if point['step'] in ordinary_pincer() and all(actor in ('SpireShield','SpireSpear') for actor,a,b in pending):
        archive = ordinary_pincer()[point['step']]
        original = [a['back_attack'] for a in archive['ordinary_original_click']]
        prior = [a['back_attack'] for a in archive['original_command_bridge']]
        assert original == [i+1!=vector[3151] for i in (0,1)]
        assert prior == ['backattack' in r for r in native] and prior != original
        return 'original_command_bridge_skipped_native_turn_ordinary_click_matches_S'
    if all(k=='Exploder' and a.get('explosive') in (1,2,3) and {x:v for x,v in a.items() if x!='explosive'}==b and 'explosive' not in b for k,a,b in pending):return 'missing_Exploder_timer_from_public_monster_power_fields'
    return 'unresolved'


def run(direct=False):
    key='DIRECT' if direct else 'SEGMENTS'
    source=json.loads((compare.HERE/(key+'.json')).read_bytes()); route=json.loads((arena.HERE/'ACT4_FURTHEST.json').read_bytes())
    by_state={}; counts=Counter()
    for r in source['differences']:by_state.setdefault((r['step'],r['screen']),[]).append(r)
    engine=cultist_blast.make_engine();session=cultist_blast.make_session(engine);f=session.reset(compare.SEED,ascension=20,final_act=True);index=0;out=[]
    for tag,step,g in compare.raw_frames(direct):
        while index<step:f=natural.step(session,f,route['actions'][index]);index+=1
        key2=(step,g['screen_type'])
        for p in by_state.pop(key2,[]):
            verdict=field_status(p,g,f.state.vector);counts[verdict]+=1
            out.append(dict(step=step,floor=g['floor'],field=p['field'],verdict=verdict))
    assert not by_state and len(out)==len(source['differences'])
    report=dict(original_source=key+'.json',comparable_group_attempts=source['total'],unavailable_hud=len(source['pending_original_hud']),raw_value_unequal=len(out),
           exact_before_aliases=source['total']-len(out)-len(source['pending_original_hud']),categories=dict(counts),records=out)
    (compare.HERE/(key+'_DECISIONS.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(dict(counts),flush=True)

if __name__=='__main__':run('--single-process' in sys.argv)
