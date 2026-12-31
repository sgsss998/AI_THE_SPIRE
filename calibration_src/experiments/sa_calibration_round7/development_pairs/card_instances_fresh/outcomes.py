"""Measure real gameplay outcomes on every frame, while retaining the full original S/A verdict."""
from types import SimpleNamespace
from experiments.sa_calibration_round3.fresh.replay import norm
from ... import campaign
from ...background_native.development_start import HERE as NATIVE
from ...event_results.session import deck
from ...double_split.coordinates import rows as monster_rows
from ..elite_modifiers.paired_orders import POTIONS
from ..combined_combat import native_compare as controls
from ...seven_runner.native_retail import monster_id,native_frame
from ..hexaghost_terminal import edition
from ..hexaghost_burn.compare import compose
from . import observer,prefix

def test(index=9):
    folder=NATIVE/'development'/f'random{index:02d}'/('seven01' if index==9 else 'charm01')
    frames={}
    prior=controls.methods.make_comparator
    def measured(sig):
        base=prior(sig)
        def compare(e,f,snap):
            issues=base(e,f,snap)
            game=snap['raw']['game_state'];v=f.state.vector
            ids=e._source._backend.CARD_IDS
            terminal=game['screen_type']=='GAME_OVER'
            fields={'hp':(game['current_hp'],int(v[0])),'max_hp':(game['max_hp'],int(v[1])),
                    'gold':(game['gold'],int(v[2])),'floor':(game['floor'],int(v[3])),'terminal':(terminal,f.done),
                    'permanent_deck':(sorted((c['id'],c['upgrades']) for c in game['deck']),sorted((ids[n-1],u) for n,u in deck(v))),
                    'potions':([p['id'] for p in game['potions']],[POTIONS[n] if n else 'Potion Slot' for n in v[17:17+int(v[16])]])}
            if game.get('combat_state') and v[7]:
                native=[]
                for m in game['combat_state']['monsters']:
                    if m['current_hp']<=0 or m['is_gone']:continue
                    damage,hits=(m['move_adjusted_damage'],m['move_hits']) if m['intent'].startswith('ATTACK') else (0,0)
                    native.append((norm(m['id']),m['current_hp'],m['max_hp'],m['block'],damage,hits))
                actors=monster_rows(native_frame(f))
                names=e._source._backend.MONSTER_NAMES
                live=[(norm(monster_id(names[int(r[0])-1])),*map(int,(r[1],r[2],r[3],r[8],r[9])))
                      for r in actors if r[0] and r[1]>0]
                fields['living_enemies_with_intents']=(native,live)
            frames[(snap['session'],snap['sequence'])]=dict(
                fields=list(fields),different={k:dict(original=a,model=b) for k,(a,b) in fields.items() if a!=b})
            return issues
        return compare
    parent=SimpleNamespace(**dict(vars(controls),methods=SimpleNamespace(**dict(vars(controls.methods),make_comparator=measured))))
    full=compose(parent).adjudicate(folder,edition.__name__,True)
    ordered=prefix.journal(folder/'ACTIONS.jsonl')
    checks={};differences=[];seen=set()
    for row in ordered:
        for phase in ('before','after'):
            snap=row[phase];key=(snap['session'],snap['sequence'])
            if key in seen or key not in frames:continue
            x=frames[key];seen.add(key)
            for name in x['fields']:checks[name]=checks.get(name,0)+1
            if x['different']:differences.append(dict(index=row['index'],phase=phase,fields=x['different']))
    assert len(seen)==len(frames)
    action_issues=[dict(index=row['index'],issues={k:row['action_review'][k] for k in ('missing','unbound','unmatched_model_actions') if row['action_review'][k]})
                  for row in full['rows'] if any(row.get('action_review',{}).get(k) for k in ('missing','unbound','unmatched_model_actions'))]
    result=dict(game=index,signature=edition.interface_signature().state_sha256,journal=full['journal_sha256'],
                executed=full['checked_original_inputs'],original=full['original_inputs'],naturally_replayed=full['naturally_replayed'],
                observations=len(seen),field_counts=checks,field_differences=differences,legal_menu_differences=action_issues,
                terminal=ordered[-1]['after']['raw']['game_state']['screen_state'],full_state_passed=full['passing_in_measured_scope'])
    campaign.write(observer.HERE/f'OUTCOMES_{index}.json',result)
    print(len(seen),checks,len(differences),len(action_issues),differences[:1],flush=True)
if __name__=='__main__':test()
