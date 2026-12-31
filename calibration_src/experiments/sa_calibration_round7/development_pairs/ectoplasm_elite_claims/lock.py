from . import edition,original,paired,session,source

def verify():
    rd=source.campaign.read
    p=source.HERE;sig=edition.interface_signature().metadata()
    matched=rd(p/'PAIRED.json')
    assert matched['edition']==sig and (matched['branches'],matched['states'])==(14,48)
    assert sum(len(r['checked'])-1 for r in matched['records'])==34
    assert [r['index'] for r in rd(p/'ROUTES.json')]==list(source.CASES)
    expected=[(334,22,'loss'),(187,12,'unsupported'),(296,19,'unsupported')]
    for ix,(steps,floor,reason) in zip(source.CASES,expected,strict=True):
        row=rd(p/f'NATURAL_{ix}.json')
        assert row['edition']==sig and row['repeat']['matched'] and (row['inputs'],row['floor'],row['reason'])==(steps,floor,reason)
        assert row['replayed_failed_input']==[row['failed_input']] and not row['semantic'] and not row['partial']
    for rec in matched['records']:
        assert source.campaign.sha(p/('ORIGINAL_'+rec['name']+'.json'))==rec['original']
    negatives=rd(p/'NEGATIVES.json')
    assert negatives['signature']==sig['state_sha256'] and len(negatives['rejected'])==9 and negatives['original_wallet']==[99,145]
    assert source.campaign.sha(p/'RETAIL_UNBLOCKED_GOLD.json')==negatives['unblocked_gold']
    assert [r['index'] for r in rd(p/'SUCCESSORS.json')]==[5965,7039]
    tests=rd(p/'TESTS.json');assert (tests['tests'],tests['failures'],tests['errors'])==(4,0,0)
    files=[f for f in p.iterdir() if f.is_file() and f.name!='FILES.json']
    external=[source.BATCH/'manifest.json',p.parent/'combined_hand_and_sear/FILES.json',original.chest_fixture.HERE/'RelicOffer.java',
              original.elite_fixture.HERE/'FixtureInventory.java',original.elite_fixture.HERE/'peer.py']
    result=dict(edition=edition.__name__,signature=sig['state_sha256'],parent=source.parent.interface_signature().state_sha256,
                original_branch_states=[14,48],source={str(f.relative_to(source.campaign.HERE)):source.campaign.sha(f) for f in external},
                files={f.name:source.campaign.sha(f) for f in sorted(files)})
    out=p/'FILES.json'
    if out.exists():assert rd(out)==result
    else:source.campaign.write(out,result)
    print(len(files),source.campaign.sha(out),flush=True)
if __name__=='__main__':verify()
