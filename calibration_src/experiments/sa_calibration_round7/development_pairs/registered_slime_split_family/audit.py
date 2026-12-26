"""Recheck all signed native decisions and full historical routes from the original 59-case classification."""
from collections import Counter,defaultdict
from pathlib import Path
from . import campaign,edition,source

def group(case):
    before,after=case['before'],case['after']
    if case['initial_boss_split']:return 'slime_boss_first_split'
    old=[m[0] for m in before];new=[m[0] for m in after]
    if old!=new and any(n.startswith(('SPIKE_SLIME_','ACID_SLIME_')) for n in old+new):
        return 'slime_family_roster_change'
    deaths=[i for i in range(len(old)) if old==new and before[i][1]>0 and after[i][1]==0]
    if deaths:return 'new_death_'+'+'.join(sorted(before[i][0] for i in deaths))
    return 'existing_casualty_or_picker'

def run():
    sig=edition.interface_signature().state_sha256
    classification=campaign.files.read(source.HERE/'CLASSIFICATION.json')
    groups=defaultdict(list)
    for case in classification['rows']:groups[group(case)].append(case['index'])
    cases=classification['initial_boss_splits']
    batch=campaign.files.read(source.HERE/'NATURAL.json')
    assert batch['signature']==sig and cases==[r['index'] for r in batch['cases']]
    negative=campaign.files.read(source.HERE/'NEGATIVE.json')
    assert negative['signature']==sig and negative['wrong_threshold_rejected'] and negative['wrong_action_rejected']
    frames=0;stops=[];clean=[]
    for index,row in zip(cases,batch['cases'],strict=True):
        docs=source.HERE/'paired'/sig/f'{index}.json'
        report=campaign.files.read(docs)
        assert report['signature']==sig and report['source']==campaign.files.sha(source.HERE/'menus'/f'RETAIL_{index}.json')
        assert report['rows'][-1]['step']==row['source_stop'] and not any(r['differences'] for r in report['rows'])
        assert report['rows'][-1]['model_menu'] and not report['rows'][-1]['gaps']
        assert row['archive']==campaign.files.sha(source.HERE/'routes'/sig/f'{index:04}.json.gz')
        assert row['decisions']>row['source_stop']
        frames+=len(report['rows'])
        if row['reason'] in ('loss','win') and not row['first_partial'] and not row['first_semantic']:clean.append(index)
        else:stops.append({k:row[k] for k in ('index','decisions','floor','cause','first_partial','first_semantic')})
    result=dict(signature=sig,source_cohort_signature=classification['signature'],death_cases=59,groups=groups,
                split_cases=len(cases),native_boundaries=frames,passed_old_boundary=cases,
                clean_natural=clean,remaining=stops,negative=negative)
    campaign.files.write(source.HERE/'AUDIT.json',result)
    print(len(cases),frames,len(clean),len(stops),flush=True)

if __name__=='__main__':
    run()
