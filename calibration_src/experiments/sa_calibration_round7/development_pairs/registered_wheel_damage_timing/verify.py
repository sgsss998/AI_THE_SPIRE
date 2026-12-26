"""Verify source provenance, repeatable injury timing, four actual discard branches, and original random calls."""
from . import candidate,source
from .original import HERE,files,native

def run():
    signature=candidate.interface_signature().state_sha256
    journal=files.sha(native.archive(23)/'ACTIONS.jsonl')
    baseline=files.read(HERE/'BASELINE.json');route=files.read(HERE/'ROUTE_23.json');controls=files.read(HERE/'CONTROLS.json')
    assert baseline['signature']==source.edition.interface_signature().state_sha256 and baseline['source']==files.sha(source.SOURCE)
    assert [x['phase'] for x in baseline['states']]==[[0,-1],[1,5],[-1,-1]]
    assert [x['hp'][0] for x in baseline['states']]==[40,40,31]
    assert controls['comparison_source']==files.sha(HERE/'controls.py') and controls['journal']==route['journal']==journal
    assert controls['signature']==route['signature']==signature and route['checked_inputs']==117 and route['resource_pairs']==234
    proof=controls['matched'];assert [x['step'] for x in proof]==[46,47,48,49]
    assert [x['controls'][1]['damage_quote'] for x in proof]==[0,0,9,0]
    original_jar='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
    reports={};raw_rng=None;total=0
    for branch in ('play','spin','prize','leave','rng'):
        p=HERE/f'ORIGINAL_{branch}.json';pp=HERE/f'PAIRED_{branch}.json'
        original=files.read(p);pair=files.read(pp)
        assert original['source']==original_jar and original['journal']==journal and original['seed']==route['seed']
        assert original['prefix']==45 and original['status']=='settled'
        assert pair['signature']==signature and pair['native']==files.sha(p) and pair['matched'] and all(x['same'] for x in pair['checks'])
        rows=original['rows'];options=['play','spin','prize?','leave','x=5']
        if branch!='rng':
            label=branch+'?' if branch=='prize' else branch;i=options.index(label);options.insert(i,label)
            assert rows[i]['cmd']=='potion discard 0' and rows[i]['belt'][0]==['LiquidMemories',False,True]
            assert rows[i+1]['belt'][0]==['Potion Slot',False,False]
            assert all(r['belt'][0][0]==('LiquidMemories' if j<=i else 'Potion Slot') for j,r in enumerate(rows))
        else:
            words=[list(map(int,r['wheel'])) for r in rows]
            assert words[:2]==[[*baseline['states'][0]['words'],0]]*2 and words[2:]==[[*baseline['states'][1]['words'],5]]*3
            assert all(x['misc']==words[j][:3] for j,x in enumerate(pair['states']))
            raw_rng=words
        assert [r['choice'] for r in rows]==options and [r['hp'] for r in rows]==[31 if c in ('leave','x=5') else 40 for c in options]
        assert all(r['max_hp']==66 and r['gold']==119 and r['floor']==2 for r in rows)
        reports[branch]=dict(original=files.sha(p),paired=files.sha(pp),states=len(rows),checks=len(pair['checks']));total+=len(pair['checks'])
    assert raw_rng and len(controls['rejected'])==17
    out=dict(signature=signature,parent_signature=baseline['signature'],original_game=original_jar,journal=journal,
             seed=route['seed'],native_branches=reports,paired_checks=total,physical_controls=files.sha(HERE/'CONTROLS.json'),
             wheel_phases=['play','spin','prize?','leave','map'],original_hp=[40,40,40,31,31],original_rng=raw_rng,
             independent_prefix=117,recorded_inputs=132,held_potion='LiquidMemories',eligible='Act 1 nonlethal damage, Ring of the Snake, two belt slots, only slot 0 may hold Liquid Memories')
    files.write(HERE/'RESULT.json',out);print(total,signature,flush=True)
if __name__=='__main__':run()
