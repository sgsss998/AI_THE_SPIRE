import json
from pathlib import Path
from . import audit,build
from .. import paired
HERE=audit.HERE
def run(builds):
    inputs=[]
    for folder in builds:
        receipt=json.loads((Path(folder)/'BUILD.json').read_bytes())
        assert receipt['signature']==build.signature(receipt['profile']=='installed_fourth',receipt['openmp'])
        inputs.append(receipt)
    paired.campaign.write(HERE/'BUILDS.json',dict(local_builds=inputs))
    names=('elite_death.inc fatal_before.inc fatal_after.inc binding.cpp.inc external.cpp build.py compact.py audit.py linked.py lanes.py negative.py ordinary.py outside.py test_native.py publish.py '
           'REPORT.md RESULTS.json LINKED.json LINKED_OPENMP.json SERIAL.json OPENMP.json BEFORE_SEARCH_MENU.json HISTORICAL_MENU.json ORDINARY.json OUTSIDE_BOSS.json BUILDS.json').split()
    root=HERE.parents[4];files={str((HERE/n).relative_to(root)):paired.campaign.sha(HERE/n) for n in names}
    a=paired.campaign.read(HERE/'RESULTS.json');cs=a['cases']
    assert len(cs)==8 and not any(x['pruned_static_actions'] or x['unresolved'] for x in cs)
    published=dict(physical_cases=len(cs),public_actions=sum(len(x['mainline']) for x in cs),public_states=sum(x['states'] for x in paired.campaign.read(HERE/'LINKED.json')['samples']),
        alternative_public_actions=sum(x['counterfactual_vec_actions'] for x in cs),primitive_native_steps=sum(x['static_edges']+x['physical_picker_operations_covered_by_vector'] for x in cs),
        directly_executed_search_choices=sum(x['static_edges'] for x in cs),compact_SA=[3652,224],native_SA=[1761,146],
        compact_signatures={mode:paired.campaign.read(HERE/f)['compact_signature'] for mode,f in [('serial','LINKED.json'),('openmp','LINKED_OPENMP.json')]},
        compiled_profiles=inputs,ordinary_boss=paired.campaign.read(HERE/'OUTSIDE_BOSS.json'),trained=False,files=files)
    paired.campaign.write(HERE/'PUBLISH_NATIVE_FOURTH.json',published)
if __name__=='__main__':
    import sys
    run(sys.argv[1:])
