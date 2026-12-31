"""Bind original UUID traces, executable Gym and the 34 historical jobs to this exact layer."""
import gzip
import json
from collections import Counter
from . import edition,geometry,receipts
from .. import source
from ....deep_state.roster_offers.gate import verify_extra
from ....background_native.offscreen_probe import RETAIL


def build():
    folder=edition.HERE
    read,sha=source.campaign.read,source.campaign.sha
    sig=edition.interface_signature()
    manifest=dict(signature=sig.state_sha256,parent=edition.parent_edition.interface_signature().state_sha256,
                  parent_manifest=sha(folder.parent/'advanced/FILES.json'),
                  runtime={name:sha(folder/name) for name in edition.FILES},retail_jar=RETAIL)
    evidence=['../CASE_524.json','../original_grid.py','../peer.py','BarkTrace.java','SoulWatch.java','paired.py',
              'controls.py','gym_check.py','natural.py','gate_controls.py','release.py','COMPARISON_ERRORS.json','ALL_TARGETS.json','GYM.json','RECEIPTS.json']
    assert read(folder/'COMPARISON_ERRORS.json')==[]
    pairs=sorted(folder.glob('PAIR_*.json'));assert len(pairs)==19
    observations=0
    for pa in pairs:
        native=folder/pa.name.replace('PAIR','GRID');pair=read(pa);orig=read(native)
        assert (orig['status'],orig['errors'],orig['source'],orig['case'])==('settled',[],RETAIL,sha(folder.parent/'CASE_524.json'))
        assert pair['signature']==sig.state_sha256 and pair['retail']==sha(native) and pair['original_jar']==RETAIL
        assert len(orig['rows'])==len(pair['observations'])
        observations+=len(orig['rows']);evidence.extend((pa.name,native.name))
    controls=read(folder/'ALL_TARGETS.json');gym=read(folder/'GYM.json')
    assert controls['signature']==gym['signature']==sig.state_sha256 and len(controls['negatives'])==5
    assert {(r['first'],r['second'],r['landings']) for r in controls['branches']}=={
        (i,j,k) for i in range(7) for j in range(7) if i!=j for k in range(3)}
    assert gym['geometry']==[3657,224] and [r['before_energy']-r['after_energy'] for r in gym['outcomes']]==[1,0,0]
    manifest['evidence']={n:sha(folder/n) for n in evidence}
    manifest['routes']={}
    remaining=[];total=0;cases=source.cases()
    reasons=Counter()
    with geometry.for_runtime(edition),geometry.using(sig):
        shape=geometry.describe(sig)
        for i,c in sorted(cases.items()):
            path=folder/f'ROUTE_{i}.json.gz';report=folder/f'NATURAL_{i}.json';d=read(report)
            route=json.loads(gzip.decompress(path.read_bytes()))
            assert d['signature']==sig.state_sha256 and d['first_menu_gaps']==[] and d['original']==c['route']
            assert d['route']==sha(path) and route['audited_process_sha256']==d['receipt']
            assert d['counts']=={} and d['reason']=='loss' and route['determinism']['matched']
            receipts.verify_extra(route,shape,verify_extra)
            if d['incomplete']:remaining.append(dict(index=i,first_partial=d['first_partial'],count=d['incomplete']))
            reasons[d['reason']]+=1;total+=d['decisions']
            manifest['routes'][str(i)]={'sha256':sha(path),'result':sha(report),'process_receipt':d['receipt']}
    assert set(cases)==set(map(int,manifest['routes'])) and len(cases)==34
    source.campaign.write(folder/'FILES.json',manifest)
    source.campaign.write(folder/'RESULT.json',dict(signature=sig.state_sha256,manifest=sha(folder/'FILES.json'),
        retail_branches=len(pairs),retail_decisions=observations,all_target_and_timing_pairs=len(controls['branches']),
        negatives=controls['negatives'],gym=gym['outcomes'],complete_first=len(cases),whole_games_without_gaps=len(cases)-len(remaining),
        remaining_later=remaining,original_jobs=len(cases),decisions=total,reason_counts=dict(reasons)))

if __name__=='__main__':build()
