"""Verify the same original game, seed and source room across all four branches and the unbroken 329-input route."""
from .original import HERE,files,native
from . import source
JAR='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
CHECKPOINT='738a152577626f0e78b0e29dc1f9cdd6f5b2000549c194fd54df6029692374d1'
def run():
    baseline=files.read(HERE/'BASELINE.json');models=files.read(HERE/'MODEL.json');route=files.read(HERE/'ROUTE_25.json')
    journal=files.sha(native.archive(25)/'ACTIONS.jsonl')
    assert baseline['source']==route['reference']==files.sha(source.SOURCE) and baseline['parent']==models['parent']
    assert route['journal']==journal and route['signature']==models['signature'] and route['inputs']==329
    assert route['resource_pairs']==658 and route['terminal']==[0,76,108,16,1] and len(route['controls'])==4
    assert route['controls_source']==files.sha(HERE/'controls.py')
    assert baseline['opening']['head'][6]==1 and baseline['old_result']['head'][6]==5
    output={};allchecks=0
    for b,trial in models['cases'].items():
        p=HERE/f'ORIGINAL_{b}.json';original=files.read(p)
        assert original['source']==JAR and original['journal']==journal and original['seed']==route['seed'] and original['status']=='settled'
        if b=='brew':assert original['prefix']==232 and not original.get('original_save_sha256')
        else:assert original['original_save_sha256']==CHECKPOINT and original['original_start_step']==232 and original['prefix']==1
        tests=[]
        for j,(r,m) in enumerate(zip(original['rows'],trial['states'],strict=True)):
            for field in ('screen','hp','max_hp','gold','floor','deck','relics'):
                tests.append((j,field,r[field]==m[field]))
            tests.append((j,'ordered belt',[p[0] for p in r['belt']]==m['belt']))
            if r['screen']=='EVENT':
                assert r['choices']==['leave'] and r['options']==[dict(choice_index=0,disabled=False,text='[Leave]',label='Leave')]
                rights={110}|{105+i for i,p in enumerate(r['belt']) if p[2]}|{70+i for i,p in enumerate(r['belt']) if p[1]}
                tests.append((j,'all native controls',sorted(rights)==m['ids']))
                tests.append((j,'public event page',m['page']=='GOLDEN_WING_LEAVE' and not m['gaps']))
            else:
                assert r['map_node']==dict(symbol='?',x=5,y=11)
        assert all(item[-1] for item in tests),[item for item in tests if not item[-1]]
        assert all(a==[[],[]] for a in trial['audits'])
        if b=='brew':
            assert trial['states'][1]['belt']==['FairyPotion','AttackPotion']
            assert trial['states'][1]['rng'][2]-trial['states'][0]['rng'][2]==5
        output[b]=dict(original=files.sha(p),matched_fields=len(tests),decision_states=len(trial['states']),observed=tests)
        allchecks+=len(tests)
    assert len(output)==4
    files.write(HERE/'RESULT.json',dict(edition=models['signature'],parent=models['parent'],original_game=JAR,seed=route['seed'],journal=journal,
       result_original_offset=233,native_save=CHECKPOINT,branches=output,total_matched_fields=allchecks,
       natural_inputs=329,paired_resource_boundaries=658,ending=route['terminal'],action_bindings=route['controls'],negative_controls=route['rejected'],
       physical_comparator=route['controls_source'],runtime_files={n:files.sha(HERE/n) for n in ('candidate.py','session.py')}))
    print(allchecks,models['signature'],flush=True)
if __name__=='__main__':run()
