"""Check current sources, preregistration provenance, successful spawn, paired actions and natural game endpoints."""
from . import campaign,edition

def run():
    f=campaign.files;p=campaign.HERE
    env=f.read(p/'ENVIRONMENT.json');sig=edition.interface_signature().metadata();sha=sig['state_sha256']
    assert env==campaign.environment(edition.__name__) and env['interface']==sig
    assert [sig['observation_dimension'],sig['actions']]==[3652,224]
    spawn=f.read(p/'SPAWN.json')
    assert spawn['signature']==sig and spawn['fixed']['repeat']['matched'] and spawn['development']['repeat']['matched']
    reg=f.read(p/'REGISTRATION.json');assert reg['signature']==sha and [r['count'] for r in reg['sources']]==[200,10000]
    assert all(r['rejected']==['strategy','seed','rng','pitch'] for r in reg['sources']) and reg['dispatched_by_this_test']==0
    claims=f.read(p/'CLAIMS.json');assert claims['signature']==sha and [len(r['checked']) for r in claims['rows']]==[3,4,4]
    deep=f.read(p/'TERMINAL51.json');assert deep['signature']==sha and not deep['issues'] and (deep['steps'],deep['fields'])==(21,262)
    offers=f.read(p/'OFFERS.json');assert offers['signature']==sha
    assert sum(r['open'] for r in offers['results'])==7 and sum(len(r.get('branches',[])) for r in offers['results'])==27
    bandits=f.read(p/'BANDITS.json');assert bandits['signature']==sha and bandits['incident']['index']==bandits['loot']['index']==2177
    old=f.read(p/'ELEVEN_FIXED.json');assert old['signature']==sig and len(old['cases'])==11 and old['input_count']==1855
    originals=f.read(p/'ORIGINAL9.json');assert originals['signature']==sha and (originals['natural'],originals['fully_matched'],originals['original_inputs'],originals['field_groups'])==(9,8,2000,37053)
    assert originals['games'][-1]['cause_counts']==dict(uncertain_corpse_powers=38,state=23)
    files=sorted(i for i in p.rglob('*') if i.is_file() and '__pycache__' not in i.parts and i.name!='FILES.json')
    data=dict(edition=edition.__name__,signature=sha,runner_sources=len(env['runner_sources']),
              development_inputs=[200,704,10000],measured_development_only=True,
              files={str(path.relative_to(p)):f.sha(path) for path in files})
    out=p/'FILES.json'
    if out.exists():assert f.read(out)==data
    else:f.write(out,data)
    print(len(files),f.sha(out),flush=True)
if __name__=='__main__':run()
