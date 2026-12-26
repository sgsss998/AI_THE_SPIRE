"""Verify the original game's physical hand menu when a thrown bottle can hit three Sentries."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native import hand_replay
from ..combined_combat import native_compare as actor_checks
from ..gremlin_live_targets.wide import compare as actors
from ..hexaghost_burn.compare import compose
from .run import HERE,campaign,development_start,digest,edition

def targets(snap,capture):
    raw=snap['raw']
    game=raw['game_state']
    if game['screen_type']!='HAND_SELECT':
        return None
    thrown=[i for i,p in enumerate(game['potions']) if p['can_use'] and p['requires_target']]
    if not thrown:return hand_replay.hand_actions(snap,capture)
    if thrown!=[1] or game['potions'][1]['id']!='Poison Potion':
        raise ValueError('Unmeasured original hand-selection potion')
    sentries=game['combat_state']['monsters']
    native=capture['monsters']
    if (len(sentries)!=3 or len(native)!=3 or 'potion' not in raw['available_commands']
            or not capture['potions'][1]['target_required'] or capture['potions'][1]['id']!='Poison Potion'
            or 'potion_use' not in capture['independent_legal_actions']['unknown_domains']):
        raise ValueError('Unbound original potion menu')
    for i,(m,n) in enumerate(zip(sentries,native,strict=True)):
        if (m['id']!=n['id'] or m['id']!='Sentry' or m['current_hp']!=n['hp'] or n['hp']<=0
                or m['max_hp']!=n['max_hp'] or m['block']!=n['block'] or n['class']!='com.megacrit.cardcrawl.monsters.exordium.Sentry'
                or m['is_gone'] or m['half_dead'] or any(n[k] for k in ('escaped','half_dead','is_dead','is_dying','is_escaping'))):
            raise ValueError('Ambiguous or unavailable original target')
        selected=len(game['screen_state']['selected'])
        if selected not in (0,1):raise ValueError('Unmeasured selection size')
        suffix=f'{i}-selected' if selected else str(i)
        evidence=campaign.read(HERE/f'POISON_{suffix}.json')
        before=evidence['states'][0]
        powers={p['id']:p['amount'] for p in m['powers']}
        if (before[i]!=dict(hp=n['hp'],powers=powers) or evidence['target']!=i or evidence['prefix']!=89+selected or evidence['seed']!=game['seed']
                or evidence['commands'][0]!=f'potion use 1 {i}' or evidence['archive_sha256']!=digest(HERE/evidence['archive'])):
            raise ValueError('Physical target trial differs from this capture')
    belt=list(game['potions'])
    belt[1]=dict(belt[1],can_use=False)
    remainder=hand_replay.hand_actions(dict(snap,raw=dict(raw,game_state=dict(game,potions=belt))),capture)
    return sorted({*remainder,76,81,86})

paired=bind(actors.paired_run,native_hand_actions=targets)
wide=bind(actor_checks.broader,paired=SimpleNamespace(run=paired))
adjudicate=compose(SimpleNamespace(**dict(vars(actor_checks),broader=wide))).adjudicate

def run(name):
    parent=development_start.HERE/'development'/name
    dest=parent/'recording'
    report=adjudicate(dest,edition.__name__,False)
    report['experiment_purpose']='pre-freeze development'
    campaign.write(dest/'COMPARISON.json',report)
    end=campaign.read(dest/'RESULT.json')['terminal']['raw']['game_state']
    result=dict(edition=edition.__name__,seed=report['seed'],generated_by_original=True,
        original_seed_set=campaign.read(dest/'AUTOSAVE_SEED.json')['seed_set'],floor=end['floor'],hp=end['current_hp'],gold=end['gold'],
        native_steps=report['original_inputs'],paired=report['checked_original_inputs'],field_checks=report['field_group_checks'],
        first_difference=report['first_problem'],passed=report['passing_in_measured_scope'],comparison_sha256=digest(dest/'COMPARISON.json'),
        trace_sha256=report['journal_sha256'],official_holdout=False)
    campaign.write(parent/'REPORT.json',result)
    print(result['paired'],result['native_steps'],result['field_checks'],str(result['first_difference'])[:500],flush=True)
if __name__=='__main__':
    import sys
    run(sys.argv[1])
