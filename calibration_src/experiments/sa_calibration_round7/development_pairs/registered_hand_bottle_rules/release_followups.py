"""Verify and hash the independently reproducible Swift and colorless-offer successors."""
import gzip,json,sys
from . import source
from .bark import receipts
from .swift import edition as swift,geometry as swift_geometry
from .offer_brew import edition as offer,geometry as offer_geometry
from ...deep_state.roster_offers.gate import verify_extra
from ...background_native.offscreen_probe import RETAIL

def record(layer,geometry):
    folder=layer.HERE;sig=layer.interface_signature()
    read,sha=source.campaign.read,source.campaign.sha
    archive=folder.parent/('bark' if layer is swift else 'swift')/'FILES.json'
    sources={p:sha(folder/p) for p in layer.FILES}
    evidence=['original.py','paired.py','natural.py','../release_followups.py']
    previous=source.HERE/('LATER_1471.json' if layer is swift else 'LATER_9005.json')
    native_files=sorted(folder.glob('OTHER_*.json' if layer is swift else 'RETAIL_*.json'))
    assert len(native_files)==(4 if layer is swift else 9)
    frame_count=0
    for p in native_files:
        q=folder/('PAIR_'+p.name.split('_',1)[1]);o=read(p);paired=read(q)
        assert o['status']=='settled' and o['errors']==[] and o['case']==sha(previous) and o['source']==RETAIL
        assert paired['signature']==sig.state_sha256 and paired['retail']==sha(p)
        frame_count+=len(o['rows'])
        evidence.extend([p.name,q.name])
    if layer is offer:
        controls=read(folder/'GYM.json')
        assert controls['signature']==sig.state_sha256 and len(controls['paths'])==9
        evidence+=['gym_check.py','GYM.json']
    existing=read(archive)
    assert existing['signature']==layer.parent_edition.interface_signature().state_sha256
    manifest=dict(signature=sig.state_sha256,parent=existing['signature'],parent_manifest=sha(archive),runtime=sources,
        original_jar=RETAIL,original_input=sha(previous),evidence={p:sha(folder/p) for p in evidence},routes={})
    completed=0;total=0;incomplete=[]
    with geometry.for_runtime(layer),geometry.using(sig):
        shape=geometry.describe(sig)
        for i,c in sorted(source.cases().items()):
            p=folder/f'NATURAL_{i}.json';d=read(p);route=folder/f'ROUTE_{i}.json.gz'
            r=json.loads(gzip.decompress(route.read_bytes()))
            assert d['signature']==sig.state_sha256 and d['original']==c['route'] and not d['first_menu_gaps']
            assert d['reason']=='loss' and not d['counts'] and r['determinism']['matched'] and r['audited_process_sha256']==d['receipt']
            assert d['route']==sha(route)
            receipts.verify_extra(r,shape,verify_extra)
            manifest['routes'][str(i)]=dict(route=sha(route),result=sha(p),process_receipt=d['receipt'])
            total+=d['decisions']
            if d['incomplete']:incomplete.append(dict(index=i,first=d['first_partial'],count=d['incomplete']))
            else:completed+=1
    assert len(manifest['routes'])==34
    source.campaign.write(folder/'FILES.json',manifest)
    result=dict(signature=sig.state_sha256,manifest=sha(folder/'FILES.json'),retail_branches=len(native_files),
        retail_decisions=frame_count,original_jobs=34,complete_first=34,whole_games_without_gaps=completed,
        decisions=total,losses=34,later=incomplete)
    source.campaign.write(folder/'RESULT.json',result)
    print(folder.name,result['signature'],result['manifest'],completed,total,flush=True)

if __name__=='__main__':
    for name in sys.argv[1:]:
        record(*{'swift':(swift,swift_geometry),'offer':(offer,offer_geometry)}[name])
