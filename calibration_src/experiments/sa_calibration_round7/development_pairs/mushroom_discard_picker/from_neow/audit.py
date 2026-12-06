"""Audit all captured gameplay fields, including any initial difference, on each accessible prefix."""
import gzip,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..reward import edition,source
from ...incense_elite_reward import original_fields
from ...combined_hand_and_sear import native_compare,campaign
from ...following_combat.capture import replay,step
from ....background_native.adjudicate import bind_native
from . import grid
from .plan import HERE

def run(label):
    folder=HERE/label if label else HERE
    plan=source.campaign.read(folder/'PLAN.json')
    result=source.campaign.read(folder/'ELITE_NATURAL.json')
    assert plan['signature']==edition.interface_signature().state_sha256 and result['simulation_prefix']==source.campaign.sha(folder/'PLAN.json')
    fields=bind(original_fields.run,edition=edition)
    fields(folder,'PLAN.json')
    journal=original_fields.readlines(folder/'ELITE_NATURAL_ACTIONS.jsonl.gz')
    packets={(r['session'],r['sequence']):r for r in original_fields.readlines(folder/'ELITE_NATURAL_packets.jsonl.gz')}
    with TemporaryDirectory() as tmp:
        file=Path(tmp)/'oracle.jsonl';file.write_bytes(gzip.decompress((folder/'ELITE_NATURAL_native.jsonl.gz').read_bytes()))
        bind_native(journal,packets,[file],result['original_launch'])
    verify=[]
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        e,s,f=replay(edition,plan['job'],[])
        for i,r in enumerate(journal):
            row=r;game=r['before']['raw']['game_state']
            if game['screen_type']=='SHOP_SCREEN' and 'choice_list' not in game and 'choose' not in r['before']['raw']['available_commands']:
                snap=r['before'];row=dict(r,before=dict(snap,raw=dict(snap['raw'],game_state=dict(game,choice_list=[]))))
            mapped,proof=grid.original_action(row,f,e,native_compare.original_action);expected=plan['rows'][i]['action']
            assert mapped==expected,(i,mapped,expected);f=step(s,f,expected)
            if f.page=='LIQUID_MEMORIES_DISCARD' or game['screen_type']=='GRID':
                verify.append(dict(index=i+1,command=r['command'],model_action=mapped,evidence=proof))
    measured=source.campaign.read(folder/'ELITE_FIELDS.json')
    terminal=journal[-1]['after']['raw']['game_state']
    if result['status']=='natural_terminal':
        assert len(journal)==315 and f.done and terminal['screen_type']=='GAME_OVER' and not terminal['screen_state']['victory']
        assert terminal['floor']==f.state.vector[3] and terminal['current_hp']==f.state.vector[0]==0
    summary=dict(signature=plan['signature'],seed=plan['seed'],original=source.campaign.sha(folder/'ELITE_NATURAL.json'),status=result['status'],
        matched_inputs=len(journal),states=measured['states'],groups=measured['group_checks'],differences=measured['differences'],
        first_difference=measured['differences'][0] if measured['differences'] else None,grid_binding=verify,
        final_floor=terminal['floor'],final_hp=terminal['current_hp'],actual_terminal=terminal['screen_type']=='GAME_OVER',simulation_terminal=f.done,
        still_expected=len(plan['rows'])-len(journal))
    source.campaign.write(folder/'AUDIT.json',summary)
    print({k:v for k,v in summary.items() if k not in ('differences','grid_binding','first_difference')},flush=True)
if __name__=='__main__':run(sys.argv[1] if sys.argv[1:] else '')
