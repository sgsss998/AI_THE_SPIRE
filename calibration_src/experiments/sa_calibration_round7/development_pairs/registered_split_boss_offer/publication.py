"""Publish the four original choices, independent negative controls, and signature-bound 290-input replay."""
from . import source,edition
def run():
    h=source.HERE;read,sha=source.files.read,source.files.sha;sig=edition.interface_signature().state_sha256
    evidence=read(h/'PAIRED.json');b=read(h/'BRANCHES.json');assert evidence['signature']==b['signature']==sig and len(b['negative'])==7
    assert len(b['registered'])==len(evidence['tested'])==4
    g=read(h/'ROUTE_CHECKPOINT.json');assert g['signature']==sig and g['original']==g['replayed']==290
    files=dict(runtime={p:sha(h.parent.parent/p) for p in edition.FILES},calibration={p:sha(h/p) for p in ('source.py','original.py','check.py','paired.py','route.py','publication.py','release_check.py')},retail={},results={p:sha(h/p) for p in ('BRANCHES.json','PAIRED.json','ROUTE_18.json','ROUTE_CHECKPOINT.json','SUPERSEDED.json')})
    for expected,z in zip(b['registered'],evidence['tested'],strict=True):
        p=h/f"RETAIL_SPLIT_{z['choice']}.json";r=read(p)
        assert z['native']==sha(p) and r['source']==source.RETAIL and r['status']=='settled'
        assert len(z['rows'])==len(r['rows'])==3 and z['name']==expected['face'] and not any(z0['action_gaps'] for z0 in z['rows'])
        files['retail'][p.name]=sha(p)
    manifest=dict(signature=sig,parent=b['parent'],source_game=source.RETAIL,source_journal=b['native'],original_edition_replay=b['old_replay'],full_route=g["full_replay_sha"],**files)
    source.files.write(h/'FILES.json',manifest);summary=dict(signature=sig,parent=b['parent'],manifest=sha(h/'FILES.json'),native_choices=4,native_rows=12,denied=7,
        earlier_blocked=261,original_replayed=g['replayed'],original_inputs=g['original'],field_groups=g['fields'],remaining_global_at_comparison=g['global_findings'],whole_game_passed=g['global_passed'])
    source.files.write(h/'RESULT.json',summary);print(summary,flush=True)
if __name__=='__main__':run()
