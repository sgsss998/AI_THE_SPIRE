"""Verify the signed edition, original-client locks, exhaustive choices and fixed-policy routes."""
import json,gzip
from . import source,edition,core_entry,original
from ...background_native.offscreen_probe import RETAIL

def verify():
    results=[];version=edition.interface_signature().state_sha256
    assert version and version!=source.parent.interface_signature().state_sha256
    recorded=source.campaign.read(source.HERE/'RETAIL_PAIRS.json');assert recorded['original']==RETAIL
    for i in (1052,2353):
        case=source.campaign.read(source.HERE/f'SOURCE_{i}.json');old=source.case(i)
        pairs=source.campaign.read(source.HERE/f'PAIRS_{i}.json');slots=source.campaign.read(source.HERE/f'ALL_SLOTS_{i}.json')
        natural=source.campaign.read(source.HERE/f'NATURAL_{i}.json');route=source.HERE/f'route-{i}.json.gz';game=json.loads(gzip.decompress(route.read_bytes()))
        assert case['archive']==source.campaign.sha(source.capture.HERE/f'CASE_{i}.json') and case['parent']==source.parent.interface_signature().state_sha256
        assert all(p['version']==version for p in (pairs,slots,natural))
        assert slots['branches']==len(slots['outcomes'])
        if i==1052:assert slots['outcomes']==[p[:4] for p in recorded['pairs']] and len(recorded['pairs'])==31*30
        else:assert slots['outcomes']==[[j,b,*case['offers'][j]] for j in range(20) for b in (False,True)]
        for branch in pairs['checks']:
            path=source.HERE/('ORIGINAL_'+branch['name']+'.json');doc=source.campaign.read(path)
            assert branch['raw']==source.campaign.sha(path) and doc['source']==RETAIL and doc['case']==source.campaign.sha(source.HERE/f'SOURCE_{i}.json')
            fixture,peer,where=('AugmentPosition.java','aug_peer.py',source.HERE) if i==1052 else ('LibraryPosition.java','peer.py',original.old.HERE)
            assert doc['fixture_sources'][fixture]==source.campaign.sha(where/fixture) and doc['peer']==source.campaign.sha(where/peer)
            assert doc['status']=='settled' and doc['rows'][-1]['screen']=='MAP'
        assert source.campaign.sha(route)==natural['route'] and game['actions'][:len(old['actions'])]==old['actions']
        assert natural['reason']==game['reason']=='loss' and natural['total_inputs']==len(game['actions']) and game['determinism']['matched']
        assert natural['trace']==game['trace_sha256']==game['determinism']['repeat_trace_sha256']
        assert (natural['floor'],natural['total_inputs'],natural['warnings'])==((31,609,0) if i==1052 else (30,442,3))
        results.append(dict(index=i,seed=game['seed'],signed_source_states=sum(r['frames'] for r in pairs['checks']),
                        original_runs=len(pairs['checks']),physical_branches=slots['branches'],whole_game_steps=natural['total_inputs'],
                        floor=natural['floor'],outcome=natural['reason'],remaining=game['action_gap_counts']))
    return dict(version=version,core=core_entry.interface_signature().state_sha256,parent=source.parent.interface_signature().state_sha256,
                 dimension=[3652,224],retail=RETAIL,results=results)
if __name__=='__main__':
    r=verify();print(json.dumps(r,ensure_ascii=False,indent=2))
    if (source.HERE/'RESULT.json').exists():assert r==source.campaign.read(source.HERE/'RESULT.json')
    else:source.campaign.write(source.HERE/'RESULT.json',r)
