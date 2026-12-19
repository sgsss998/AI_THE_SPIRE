"""Tabulate measured original comparisons, counterexamples and all from-start simulator continuations."""
from collections import Counter
from . import positions,candidate
from ... import campaign
from ..v78.retained import HERE as previous

def run():
    d=positions.HERE;cases=campaign.read(d/'POSITIONS.json')['indices'];assert len(set(cases))==38
    parity=campaign.read(d/'PARITY.json');nn=campaign.read(d/'NATURAL.json')
    originals=[campaign.read(d/f'RETAIL_{i}.json') for i in cases]
    sims=[campaign.read(d/f'BRANCHES_{i}.json') for i in cases]
    old=[campaign.read(previous/'previously_flagged'/f'{i}.json')['after'] for i in cases]
    current=[campaign.read(d/f'NATURAL_{i}.json') for i in cases]
    alternate=[campaign.read(d/f'CONTROL_{k}.json') for k in ('unmatched','frozen-power','curse-resources','curse-blocked')]
    n_pairs=sum(len(b['pairs']) for b in sims);n_wins=sum(r[2] is not None for b in sims for r in b['pairs'])
    total_inputs=sum(len(x['native_inputs']) for x in parity['rows'])
    gaps=Counter()
    for i,r in zip(cases,current,strict=True):
        f=r['first_partial']
        if f:
            assert f['step']>r['prefix_verified'] or f['after']['page'] not in ('MATCH_INTRO','MATCH_RULES','MATCH_BOARD')
            gaps.update((f['after'].get('gaps') or []))
    assert all(r['status']=='settled' and r['comparison']['layout'] and r['comparison']['remaining']==10 for r in originals)
    return dict(signature=parity['signature'],candidate_wrap='experiments.sa_calibration_round7.development_pairs.matching_inventory.candidate.wrap',
        controlled_original_positions=len(originals),controlled_original_inputs=total_inputs,controlled_original_decision_rows=parity['native_decision_rows'],
        controlled_original_physical_cells=sum(len(c['layout']) for c in [campaign.read(d/f'CASE_{i}.json') for i in cases]),
        original_paired_upgraded_observed=sum(bool(r['comparison']['acquired'][0][1]) for r in originals),
        native_confirmed_relic_types=len(campaign.read(d/'BEHAVIOR.json')['observed_relics']),
        native_confirmed_nonempty_potion_types=len(campaign.read(d/'BEHAVIOR.json')['observed_belt']),
        simulator_ordered_first_pairs=n_pairs,simulator_winning_ordered_pairs=n_wins,simulator_mismatched_ordered_pairs=n_pairs-n_wins,
        simulator_upgraded_ordered_pairs=sum(bool(r[2] and r[2][1]) for b in sims for r in b['pairs']),
        fifth_pair_and_real_map_exits=sum(len(b['closings']) for b in sims),simulator_discard_branches=sum(len(b['drops']) for b in sims),
        all_five_attempts_spent_in_simulation=True,controlled_extra_originals=[{k:r[k] for k in ('mode','clicked','obtained','stats_difference','counters_before','counters_after')} for r in alternate],
        deliberately_wrong_outcomes_rejected=len(campaign.read(d/'NEGATIVE.json')['rejected']),
        old_from_start_outcomes=dict(Counter(r['reason'] for r in old)),new_from_start_outcomes=nn['outcomes'],
        first_new_partial_reasons=dict(gaps),control_count_with_further_partial=sum(bool(r['first_partial']) for r in current),
        highest_natural_floor=max(r['floor'] for r in current),underlying_game_files_distributed=0,formal_seeds_generated=0,training_updates=0)
if __name__=='__main__':campaign.write(positions.HERE/'SUMMARY.json',run())
