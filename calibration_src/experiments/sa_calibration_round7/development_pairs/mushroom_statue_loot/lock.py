import gzip
import json
from . import source,edition,original

def run():
    home=source.HERE; campaign=source.campaign
    sig=edition.interface_signature().state_sha256
    natural=campaign.read(home/'NATURAL.json');pairs=campaign.read(home/'PAIRED.json')
    assert sig==natural['signature']==pairs['signature']
    assert (natural['previous_steps'],natural['steps'],natural['floor'],natural['outcome'],natural['warnings'])==(176,264,16,'loss',0)
    archive=home/natural['archive']
    assert campaign.sha(archive)==natural['archive_sha256']
    game=json.load(gzip.open(archive))
    assert game['trace_sha256']==game['determinism']['repeat_trace_sha256']==natural['trace']
    assert game['actions'][:176]==campaign.read(source.CASE)['actions']
    assert campaign.read(home/'RULES.json')['original']==source.RETAIL
    assert len(campaign.read(home/'NEGATIVE.json'))==5
    assert set(original.PLANS)=={r['branch'] for r in pairs['branches']}
    for branch in pairs['branches']:
        p=home/('ORIGINAL_'+branch['branch']+'.json');j=campaign.read(p)
        assert campaign.sha(p)==branch['source'] and j['peer']==campaign.sha(home/'peer.py')
        assert all(j['fixture_sources'][n]==campaign.sha(home/n) for n in j['fixture_sources'])
    files={p.name:campaign.sha(p) for p in sorted(home.iterdir()) if p.is_file() and p.name!='FILES.json'}
    campaign.write(home/'FILES.json',dict(edition=edition.__name__,parent=source.parent.interface_signature().state_sha256,
                  signature=sig,state_width=3652,action_width=224,registered=campaign.sha(source.CASE),
                  branches=len(pairs['branches']),states=pairs['states'],confirmed_inputs=pairs['confirmed_inputs'],
                  original_refusals=pairs['refusals'],files=files))
    print(sig,len(files),campaign.sha(home/'FILES.json'))
if __name__=='__main__':run()
