"""Seal this specific compatibility run and the two parent receipts used for it."""
from pathlib import Path
from . import campaign, edition, verify

def run():
    folder=campaign.HERE;files=campaign.files
    sig=verify.signature()
    assert [sig['observation_dimension'],sig['actions']]==[3652,224]
    env=files.read(folder/'ENVIRONMENT.json');assert env==campaign.environment(edition.__name__) and env['interface']==sig
    spawn=files.read(folder/'SPAWN.json')
    assert spawn['signature']==sig and all(spawn[k]['repeat']['matched'] for k in ('fixed','development'))
    combat=files.read(folder/'SEVEN_BANDITS.json');rewards=files.read(folder/'FIVE_REWARDS.json')
    shop=files.read(folder/'SHOP.json');eleven=files.read(folder/'ELEVEN_FIXED.json');originals=files.read(folder/'NINE_ORIGINALS.json')
    for result in (combat,rewards,shop,eleven):assert result['signature']==sig
    assert len(combat['rows'])==7 and sum(len(x['branches']) for x in combat['rows'])==10
    assert len(rewards['rows'])==6 and sum(len(x['frames']) for x in rewards['rows'])==37
    assert shop['historical']['after']['reason']=='loss' and shop['historical']['after']['decisions']==258
    assert [x['slot'] for x in shop['paired']]==[0,1] and all(len(r['checked'])==3 for r in shop['paired'])
    assert len(eleven['cases'])==11 and eleven['input_count']==1855 and sum(len(x['resolved']) for x in eleven['cases'])==22
    assert originals['signature']==sig['state_sha256'] and originals['edition']==edition.__name__
    assert [originals[k] for k in ('natural','fully_matched','original_inputs','field_groups')]==[9,8,2000,37053]
    for i,r in enumerate(originals['games'],1):assert r==files.read(folder/'originals'/f'{i}.json') and r['signature']==sig['state_sha256']
    last=originals['games'][-1]
    assert last['first_problem']['index']==129 and last['cause_counts']==dict(uncertain_corpse_powers=38,state=23)
    paths=sorted(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json')
    receipt=dict(entry=edition.__name__,signature=sig['state_sha256'],parent=verify.parent.interface_signature().state_sha256,shop=verify.SHOP,
                 runner_sources=len(env['runner_sources']),files={str(p.relative_to(folder)):files.sha(p) for p in paths})
    files.write(folder/'FILES.json',receipt)
    return receipt
if __name__=='__main__':print(run()['signature'])
