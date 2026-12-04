from .position import HERE,campaign,position

def run():
    pins={str(p.relative_to(HERE)):campaign.sha(p) for p in sorted(HERE.rglob('*')) if p.is_file() and p.relative_to(HERE).parts[0]!='wide' and '__pycache__' not in p.parts and p.name!='PUBLIC_FILES.json'}
    fixture=campaign.read(HERE/'ORIGINAL.json');later=campaign.read(HERE/'ORIGINAL_WITH_RNG.json');single=campaign.read(HERE/'ORIGINAL_DASH.json')
    for result,dest in [(fixture,HERE/'native_prior'),(later,HERE),(single,HERE)]:
        for n,d in result['fixture_sources'].items():
            path=position.HERE/n if n=='FixtureLeader.java' else dest/n
            assert campaign.sha(path)==d
    a=campaign.read(HERE/'NATURAL.json');b=campaign.read(HERE/'VERIFIED.json');assert a['signature']==b['qualified_signature']
    campaign.write(HERE/'PUBLIC_FILES.json',dict(scope='6585 development, no acceptance seed',case_signature=a['signature'],signed_seven=campaign.sha(position.HERE/'LOCK.json'),tree=pins))
if __name__=='__main__':run()
