"""Build a self-contained inventory only once each registered check has finished."""
import gzip
import json
from . import campaign,edition,core_entry

def run():
    root=campaign.HERE;files=campaign.files;signature=edition.interface_signature().state_sha256
    read=lambda stem: files.read(root/(stem+'.json'))
    parent=read('PARENT');assert parent['joint']==signature and parent['core']==core_entry.interface_signature().state_sha256 and len(parent['refused'])==7
    reports=[read('ORIGINAL_'+str(i)) for i in (493,4939,804)]
    assert [(len(r['branches']),r['states'],r['commands'],r['signature']) for r in reports]==[(5,18,13,signature),(7,34,27,signature),(4,30,23,signature)]
    assert reports[2]['original_rejections']==3 and reports[0]['wrong_openings_rejected']==7
    nat=read('NATURAL')
    assert nat['signature']==signature and [(r['index'],r['actions'],r['floor'],r['warnings']) for r in nat['cases']]==[(493,223,14,1),(4939,184,10,0),(804,264,16,0)]
    for r in nat['cases']:
        route=root/r['archive']
        assert files.sha(route)==r['archive_sha256'] and r['reason']=='loss' and r['repeated']
        full=json.load(gzip.open(route));assert full['determinism']['repeat_trace_sha256']==full['trace_sha256']==r['trace']
    spawn,reg,env=read('SPAWN'),read('REGISTRATION'),read('ENVIRONMENT')
    assert spawn['signature']['state_sha256']==signature and all(spawn[k]['repeat']['matched'] for k in ('fixed','development'))
    assert reg['signature']==signature and [r['count'] for r in reg['sources']]==[200,10000] and not reg['dispatched_by_this_test']
    assert all(len(r['rejected'])==4 for r in reg['sources'])
    assert env==campaign.environment(edition.__name__)
    du=read('DEEP_AUDIT');assert (du['actions'],du['states'],du['terminal_panache'],du['issues'],du['signature'])==(20,21,5,[],signature)
    twins,cultist,dream=map(read,('TWINS_COMPARE','CULTIST_PAIRED','DREAM_CHECKS'))
    assert all(r['combined_signature']==signature for r in (twins,cultist,dream))
    assert twins['fields']==262 and not twins['issues'] and not cultist['waiting'] and len(dream['branches'])==7
    assert all(not row.get('differences') and not row.get('blocked') for br in cultist['branches'] for row in br['rows'])
    inventory={p.name:files.sha(p) for p in sorted(root.iterdir()) if p.is_file() and p.name!='FILES.json'}
    data=dict(edition=edition.__name__,signature=signature,core=parent['core'],parent=parent['parent'],
              dependency_manifests=campaign.RECEIPTS,registered_runner_sources=len(env['runner_sources']),files=inventory)
    path=root/'FILES.json';files.write(path,data)
    print(signature,parent['core'],len(inventory),files.sha(path),flush=True)
if __name__=='__main__':run()
