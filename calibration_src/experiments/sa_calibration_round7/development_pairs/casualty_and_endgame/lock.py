"""Seal the validated package only after all registered controls, original recordings and deep branches agree."""
from . import campaign,edition

def run():
    files=campaign.files;root=campaign.HERE;sig=edition.interface_signature().metadata();sha=sig['state_sha256']
    def read(name):return files.read(root/(name+'.json'))
    env=read('ENVIRONMENT')
    assert env==campaign.environment(edition.__name__) and env['interface']==sig and (sig['observation_dimension'],sig['actions'])==(3652,224)
    spawn=read('SPAWN');assert spawn['signature']==sig and all(spawn[k]['repeat']['matched'] for k in ('development','fixed'))
    reg=read('REGISTRATION');assert reg['signature']==sha and [r['count'] for r in reg['sources']]==[200,10000] and not reg['dispatched_by_this_test']
    assert all(set(r['rejected'])=={'seed','strategy','rng','pitch'} for r in reg['sources'])
    ten=read('OFFERS10');assert ten['signature']==sha and ten['verified_branches']==39 and len(ten['cases'])==10
    nat=read('NATURAL12');assert nat['signature']==sha and len(nat['records'])==12 and all(r['repeat']['matched'] and r['inputs']>r['prefix'] for r in nat['records'])
    assert all(r['reason']=='loss' for r in nat['records'][:10]) and [(r['index'],r['floor'],r['reason']) for r in nat['records'][-2:]]==[(5965,14,'unsupported'),(7039,29,'unsupported')]
    originals=read('ORIGINAL10');assert originals['signature']==sha and (originals['natural'],originals['exact'],originals['original_inputs'],originals['field_groups'])==(10,8,2117,39267)
    assert originals['tenth']['first_problem']['index']==117 and not originals['tenth']['passing_in_measured_scope']
    assert originals['ninth_findings']==dict(state=23,uncertain_corpse_powers=38)
    assert read('REWARDS')['signature']==sha and read('REWARDS')['frames']==51 and read('BOOKS')['signature']==sha and read('BOOKS')['frames']==92
    fixed=read('ELEVEN_FIXED');assert fixed['signature']==sig and len(fixed['cases'])==11 and fixed['input_count']==1855
    t=read('TWINS_COMPARE');assert t['combined_signature']==sha and (t['steps'],t['fields'],t['issues'])==(21,262,[])
    audit=read('DEEP_AUDIT');assert audit['signature']==sha and (audit['actions'],audit['states'],audit['terminal_panache'],audit['issues'])==(20,21,5,[])
    b=read('CULTIST_PAIRED');assert b['combined_signature']==sha and not b['waiting']
    assert sum(len(r['rows']) for r in b['branches'])==81 and all(not row.get('differences') and not row.get('blocked') for br in b['branches'] for row in br['rows'])
    d=read('DREAM_CHECKS');assert d['combined_signature']==sha and len(d['branches'])==7 and len(d['actual'])==2
    refs={str(p.relative_to(root)):files.sha(p) for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'}
    data=dict(edition=edition.__name__,signature=sha,registered_inputs=len(env['runner_sources']),development_only=True,files=refs)
    p=root/'FILES.json'
    if p.exists():assert data==files.read(p)
    else:files.write(p,data)
    print(len(refs),len(env['runner_sources']),files.sha(p),flush=True)
if __name__=='__main__':run()
