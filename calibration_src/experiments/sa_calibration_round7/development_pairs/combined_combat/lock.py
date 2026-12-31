"""Bind the runnable sources, signed input inventories and development evidence without consuming blind games."""
from . import campaign,edition
from ... import campaign as files
from pathlib import Path

def seal(folder,runner,module,extras=()):
    signature=module.interface_signature().metadata();env=runner.environment(module.__name__)
    assert env==files.read(folder/'ENVIRONMENT.json') and env['interface']==signature
    fixed=files.read(folder/'FIXED_SMOKE.json');ppo=files.read(folder/'PPO.json');originals=files.read(folder/'ORIGINAL7.json')['rows']
    nine=files.read(folder/'NINE_PAIR.json');seven=files.read(folder/'SEVEN_REGRESSION.json');natural=files.read(folder/'NATURAL.json')
    assert fixed['interface']==signature and fixed['repeat']['matched'] and ppo['interface']==signature and ppo['round_trip'] and ppo['optimizer_updates']==0
    assert nine['signature']==seven['signature']==signature['state_sha256'] and natural['signature']==signature
    assert len(nine['reverse_map'])==11 and nine['rejects_half_dead'] and len(seven['all_public_actions'])==15
    assert len(originals)==7 and sum(r['inputs'] for r in originals)==1442
    names=sorted(f for f in folder.iterdir() if f.is_file() and f.name!='FILES.json')
    files.write(folder/'FILES.json',dict(entry=module.__name__,signature=signature['state_sha256'],
        runner_sources=len(env['runner_sources']),original_games=len(originals),original_inputs=sum(r['inputs'] for r in originals),
        original_groups=sum(r['original_groups'] for r in originals),inputs={p.name:files.sha(p) for p in names},
        extra_sources={str(f.relative_to(files.HERE)):files.sha(f) for f in extras}))

if __name__=='__main__':seal(campaign.HERE,campaign,edition)
