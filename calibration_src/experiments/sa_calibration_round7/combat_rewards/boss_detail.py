"""Second independent audit of enemy attacks, powers, three piles, body slots and target pairs."""
from collections import Counter
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round3.death.split import split_markers
from experiments.sa_calibration_round6.reference import write,read
from experiments.sa_calibration_round7.combat_edges.boss_purse import audit,routes
from . import boss_verify as bv,deep_candidate

def resolve_with_decoder(game,frame,engine):
    n,m=audit.resolve(game,frame,engine)
    if 'all_living_monster_powers' in m:
        bits=split_markers(frame.state.vector)
        slots=[i for i in range(5) if frame.state.vector[994+i*52]>0 and frame.state.vector[999+i*52]]
        live=m['all_living_monster_powers']
        if len(slots)==len(live):
            for idx,group in zip(slots,live):
                if bits[idx]:group['split']=-1
    return n,m


def run():
    case=bv.CASES[1]
    route=routes.run(deep_candidate,case)
    original_frames=read(bv.HERE/'BOSS_ROUTE.json')
    assert len(route['actions'])==original_frames['steps'] and route['terminal']['matched']
    levels=audit.audit(deep_candidate,route,case)
    write(bv.HERE/'BOSS_MATERIAL_AUDIT.json',levels)
    enriched=_local_dependencies(audit.audit,resolve=resolve_with_decoder)(deep_candidate,route,case)
    write(bv.HERE/'BOSS_DECODED_AUDIT.json',enriched)
    raw,_=bv.read_case(*case[:2])
    details=Counter()
    for row in original_frames['detailed_differences']:
        pair=row['fields'].get('hand_cost_playable_target')
        if pair:
            hand=raw[row['sequence']]['raw']['game_state']['combat_state']['hand']
            for i,(x,y) in enumerate(zip(*pair,strict=True)):
                if x!=y:details[(hand[i]['id'],*x,*y)]+=1
    return dict(signature=route['signature'],frames=levels['frames'],field_checks=levels['compared'],
                disagreement_groups=levels['group_differences'],using_existing_split_decoder=enriched['group_differences'],
                decision_snapshots_potion_alternatives=[(r['sequence'],r['alternative_potion_actions']) for r in original_frames['bridges']],hand_triples=[(list(key),count) for key,count in sorted(details.items())],
                decision_inputs=len(route['actions']),retail_confirmations=len(route['confirmation_bridges']),boss_actions=len(route['boss_actions']),original_death=route['terminal']['seq'])

if __name__=='__main__':
    result=run()
    write(bv.HERE/'BOSS_MEASURES.json',result)
    print(result)
