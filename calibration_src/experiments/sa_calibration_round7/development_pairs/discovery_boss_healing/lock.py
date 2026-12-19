from . import edition
from .sources import HERE,campaign
from . import retail_check
def run():
    digest=edition.interface_signature().state_sha256
    source=campaign.read(HERE/'SOURCE.json');routes=campaign.read(HERE/'ROUTES.json');cases=campaign.read(HERE/'CHECKPOINTS.json')
    assert routes['signature']==cases['signature']==digest
    stats=[(r['index'],r['outcome'],r['floor'],r['actions'],r['incomplete']) for r in routes['cases']]
    assert stats==[(1008,'loss',33,470,0),(4939,'loss',10,184,2)]
    for r in routes['cases']:
        assert campaign.sha(HERE/r['actions_archive'])==r['source_hash']
    assert len(cases['cases'])==2 and all(len(c['branches'])==4 for c in cases['cases'])
    assert campaign.read(HERE/'NEGATIVE.json')['queue']=={'-5':False,'4':False,'5':True,'6':False}
    for i in (1008,4939):
        for pick in range(4):
            row=campaign.read(HERE/f'ORIGINAL_{i}_{pick}.json')
            fixture=(HERE/'slime_fixture' if i==4939 else HERE)/'OfferRoom.java'
            assert row['fixture_sources'][fixture.name]==campaign.sha(fixture)
    for name in ('EXACT.json','EXACT_SLOW.json'):
        primary=campaign.read(HERE/name)
        assert primary['fixture_sources']['OfferRoom.java']==campaign.sha(HERE/'slime_exact'/'OfferRoom.java')
    files=sorted(f for f in HERE.rglob('*') if f.is_file() and f.name!='FILES.json' and '__pycache__' not in f.parts)
    record=dict(edition=edition.__name__,signature=digest,parent=source['parent'],natural_cases=2,first_ready_native_branches=8,extra_original_timing_forks=2,
                files={str(f.relative_to(HERE)):campaign.sha(f) for f in files})
    campaign.write(HERE/'FILES.json',record)
    print(digest,len(files),campaign.sha(HERE/'FILES.json'))
if __name__=='__main__':run()
