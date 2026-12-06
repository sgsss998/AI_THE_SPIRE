"""Rerun the original wide evidence, both complete bowl menus and the physical bottle queues."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat import evidence as base
from ..fixed_bowl import verify as bowls
from ..liquid_memory_belt import verify as liquid,fixed_compare
from . import campaign,edition,native_compare

roster=bind(base.roster,edition=edition,native_compare=native_compare,campaign=campaign)
bottles=bind(base.bottles,edition=edition,campaign=campaign)
def reward_bowls(folder):
    proxy=base.sink(folder)
    one=bind(bowls.one,edition=edition)
    bind(bowls.run,edition=edition,campaign=proxy,one=one)()
    result=campaign.files.read(folder/'RESULT.json')
    assert len(result['six'])==6 and len(result['paths'])==12
    return result

def belt(folder,all_choices=True):
    files=campaign.files;raw=files.read(liquid.HERE/'FIXED.json')['trials'];rows=[]
    take=bind(liquid.exercise,candidate=edition)
    for t in raw:
        if not all_choices and (t['index']!=fixed_compare.CASES[t['seed']] or t['mode']!=('discard' if t['seed']==8000016 else 'drink')):continue
        row=json.loads(json.dumps(take(t['seed'],t['mode'],t['index'])))
        if row!=t:raise ValueError('A recorded belt outcome changed: '+str([k for k,v in row.items() if t.get(k)!=v]))
        rows.append(row)
    with TemporaryDirectory() as tmp:
        root=Path(tmp);files.write(root/'FIXED.json',dict(trials=rows))
        for seed in fixed_compare.CASES:
            for mode in ('settled','matched'):
                name=f'fixed-{seed}-{mode}.json.gz';(root/name).symlink_to(liquid.HERE/name)
        native_check=bind(fixed_compare.run,HERE=root)
        native_check(False);native_check(True)
        native=files.read(root/'FIXED_ORIGINALS.json');matched=files.read(root/'MATCHED_ENEMIES.json')
    result=dict(edition=edition.interface_signature().metadata(),paired_cases=native,matched_original_enemies=matched,trials=rows,
                prior=files.sha(liquid.HERE/'FIXED.json'),full_choice_set=all_choices)
    files.write(folder/'LIQUID.json',result)
    return result

def all_cases(folder):
    roster(folder);bottles(folder);base.pair.compare(edition,folder/'CARD_PAIR.json');reward_bowls(folder);belt(folder)
if __name__=='__main__':
    import sys
    tests={'roster':roster,'fruit':bottles,'cards':lambda p:base.pair.compare(edition,p/'CARD_PAIR.json'),'bowl':reward_bowls,'belt':belt}
    for n in sys.argv[1:]:tests[n](campaign.HERE)
