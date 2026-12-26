"""Pin the 17 authentic firsts, the separately signed model layers, raw original branches and public histories."""
from collections import Counter
import gzip,json
from ...background_native.offscreen_probe import RETAIL
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_target_receipts import leader
from . import source,edition,flights,complete,receipts

EXTRA={'Strength Potion':[('ApplyPowerAction',2)],'GhostInAJar':[('ApplyPowerAction',1)],'LiquidBronze':[('ApplyPowerAction',3)],'DuplicationPotion':[('ApplyPowerAction',1)],
       'SteroidPotion':[('ApplyPowerAction',5),('ApplyPowerAction',5)],'CunningPotion':[('MakeTempCardInHandAction',3)],'ColorlessPotion':[('DiscoveryAction',1)],
       'BlessingOfTheForge':[('ArmamentsAction',0)],'GamblersBrew':[('GamblingChipAction',-1)],'Explosive Potion':[('VFXAction',0),('WaitAction',0),('DamageAllEnemiesAction',0)]}

verify_row=bind(leader.verify_row,receipts=receipts)

def run():
    h=source.HERE;sig=complete.interface_signature();d=h/'replays'/sig.state_sha256;read,sha=source.files.read,source.files.sha
    assert read(d/'VERIFICATION_ERRORS.json')==[] and read(d/'CONTROLS.json')['signature']==sig.state_sha256
    audit=read(h.parent/'registered_inventory_controls/AUDIT_367.json');cases=source.cases();synth={};native={};rows=0;groups=Counter();native_seeds=set();old_cases={c['index'] for c in cases};old32=read(h.parent/'registered_selection_controls/FILES.json');assert not old_cases & {int(x) for x in old32['routes']}
    old34=read(h.parent/'registered_hand_bottle_rules/offer_brew/FILES.json');assert not old_cases & {int(x) for x in old34['routes']}
    ctrl=read(d/'CONTROLS.json');origin=read(d/'ORIGIN_CHECK.json');prior=read(d/'PRIOR_TIMERS.json')
    assert all(c['scope_mutations_rejected']==6 for c in ctrl['cases']) and origin['signature']==prior['signature']==sig.state_sha256 and len(origin['unregistered_input_negatives'])==5 and len(prior['records'])==2
    for p in sorted(h.glob('RETAIL_*.json')):
        r=read(p);i,op,target=r['spec'];c=read(h/f'CASE_{i}.json');pair=read(d/p.name.replace('RETAIL','PAIR'))
        assert r['status']=='settled' and r['source']==RETAIL and r['case']==sha(h/f'CASE_{i}.json') and pair['original']==sha(p) and pair['signature']==sig.state_sha256
        assert bool(r['errors'])==(op=='reject');groups['Liquid '+op]+=1;rows+=len(r['rows']);native_seeds.add(i)
        matches=0
        for j,(x,y) in enumerate(zip(r['rows'],r['rows'][1:])):
            if x['screen']!='GRID' or not x['command'].startswith(('potion ','reject ')):continue
            matches+=1;w=x['witness'];z=y['witness'];name=next(k for k in c['inventory'] if k);a=pair['rows'][j];b=pair['rows'][j+1]
            if op=='use':
                assert z['queue']==w['queue']+[[kind,n,-1] for kind,n in EXTRA[name]],(i,name,x['command'],z['queue'])
                wire=next(k for k,v in source.old.POTIONS.items() if v==name);want=[int(wire)*6+k for k in range(2 if name=='SteroidPotion' else 1)]
                assert b['visible_pending']==a['visible_pending']+want
            else:assert z['queue']==w['queue'] and b['visible_pending']==a['visible_pending']
        assert matches==1
        native[p.name]=dict(raw=sha(p),paired=sha(d/p.name.replace('RETAIL','PAIR')),steps=len(r['rows']))
    for p in sorted(h.glob('SMITH_*.json')):
        r=read(p);i,j,preview=r['spec'];pair=d/p.name.replace('SMITH_','PAIRED_SMITH_');assert r['source']==RETAIL and r['source_case']==sha(h/f'CASE_{i}.json') and read(pair)['original']==sha(p) and read(pair)['signature']==sig.state_sha256
        assert len(r['errors'])==1;groups['smith preview' if preview else 'smith list']+=1;rows+=len(r['rows']);native_seeds.add(i);native[p.name]=dict(raw=sha(p),paired=sha(pair),steps=len(r['rows']))
    clock_native={};clock_seeds=set()
    for p in sorted(h.glob('CAUSAL_[0-9]*.json')):
        real=read(p);i=real['spec'][0];proof=d/p.name.replace('CAUSAL','CLOCK');v=read(proof);assert real['source']==RETAIL and v['signature']==sig.state_sha256 and v['original']==sha(p) and v['source']==p.name and v['original_cost']==v['model_cost']
        clock_seeds.add(i);clock_native[p.name]=dict(raw=sha(p),paired=sha(proof),cost=v['model_cost'],flights=v['flights'])
    assert len(clock_seeds)==13 and len(clock_native)==35 and native_seeds==old_cases and len(native)==37
    stops={};reasons=Counter();first=0;total=0;confirmed=0;different=[]
    with complete.geometry.for_runtime(complete),complete.geometry.using(sig):
        shape=complete.geometry.current()
        for c in cases:
            i=c['index'];path=d/f'ROUTE_{i}.json.gz';r=json.loads(gzip.decompress(path.read_bytes()));n=read(d/f'NATURAL_{i}.json');g=read(d/f'GYM_{i}.json');case=read(h/f'CASE_{i}.json')
            assert n['signature']==g['signature']==sig.state_sha256 and n['original']==c['route'] and g['route']==n['route']==sha(path) and r['audited_process_sha256']==n['process_receipt']
            assert case['signature']==source.parent.interface_signature().state_sha256 and len(case['current_gaps'])==1 and n['first_gaps']==[] and (g['verified_through']>=c['step'] if n['same_old_prefix'] else g['exact_original_prefix_verified'])
            if not n['same_old_prefix']:different.append(i)
            assert r['determinism']['matched'] and not r['semantic_counts'];target_evidence=verify_row(r,shape,complete,c['job']);first+=1;total+=len(r['actions']);reasons[r['reason']]+=1
            if g['external_boundary']:stops[i]=dict(**g['external_boundary'],cause=(r['first_partial'] or r['stop'])['after']['gaps'])
            else:assert g['ending']=='loss' and not n['incomplete'] and g['verified_through']==len(r['actions']);confirmed+=1
            synth[i]=dict(original=c['route'],case=sha(h/f'CASE_{i}.json'),route=sha(path),gym=sha(d/f'GYM_{i}.json'),record=sha(d/f'NATURAL_{i}.json'),process=n['process_receipt'],verified_target_inputs=target_evidence)
    libs=['source.py','original.py','original_smith.py','causal.py','trace.py','paired.py','paired_smith.py','clock_tests.py','controls.py','origin_check.py','prior_clocks.py','final_verify.py','verify.py','full_paired.py','trials.py','full_trials.py','full_gym.py','full_campaign.py','publication.py','../registered_target_receipts/leader.py']
    manifest=dict(signature=sig.state_sha256,core=edition.interface_signature().state_sha256,parent=source.parent.interface_signature().state_sha256,source_367=audit['report_sha256'],retail=RETAIL,
        implementation={n:sha(h/n) for n in sorted(set(edition.FILES+flights.FILES))},evidence_code={n:sha(h/n) for n in libs},supplemental_originals=clock_native,
        paired_originals=native,routes=synth,checks={n:sha(d/n) for n in ('CONTROLS.json','ORIGIN_CHECK.json','PRIOR_TIMERS.json','VERIFICATION_ERRORS.json')},superseded_fixture_failures={p.name:sha(p) for p in h.glob('FAIL_*.json')})
    source.files.write(h/'FILES.json',manifest);result=dict(signature=sig.state_sha256,manifest=sha(h/'FILES.json'),parent=manifest['parent'],core=manifest['core'],published_firsts=first,smith=4,liquid=13,
        original_branch_counts=dict(groups),original_branches=len(native),original_operations=rows,original_timing_branches=len(clock_native),full_policy_decisions=total,fully_clean_public_games=confirmed,
        different_natural_prefix_indices=different,remaining_later_gym_stops=stops,reason_counts=dict(reasons),overlap_with_previous_32=[],overlap_with_previous_34=[],unregistered_origin_negatives=len(origin['unregistered_input_negatives']),timers_from_prior_versions=len(prior['records']),original_roster_target_receipts=sum(len(v['verified_target_inputs']) for v in synth.values()))
    source.files.write(h/'RESULT.json',result);print(result,flush=True)
if __name__=='__main__':run()
