"""All gate fixtures live in pytest's temporary directory and use synthetic diagnostic seeds."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import pytest
from experiments.sa_calibration_round7.acceptance import gate
from experiments.sa_calibration_round7.background_native import adjudicate


def put(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,separators=(',',':')))
    return path


def ref(root,path,**extra):
    return dict(path=path.relative_to(root).as_posix(),sha256=gate.hashfile(path),**extra)


def shard(path,rows):
    path.write_bytes(gzip.compress(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows).encode(),mtime=0))
    return gate.hashfile(path)


def episode(seed,strategy):
    digest=hashlib.sha256(str(seed).encode()).hexdigest()
    return dict(seed=seed,strategy=strategy,reason='loss',engine_floor=54,summary_floor=54,heart_killed=False,act3_cleared=True,first_issue=None,first_partial=None,first_semantic=None,stop=None,exception=None,
        incomplete_action_sets=0,action_gap_counts={},semantic_counts={},cause=[],actions=[110,111,170],trace_sha256=digest,
        scene_counts={'act1/INVALID/EVENT_SCREEN/NEOW_TALK':1,'act2/MONSTER/BATTLE/DELEGATED':1,'act3/BOSS/BATTLE/DELEGATED':1,'act4/BOSS/BATTLE/DELEGATED':1},
        determinism=dict(checked=True,matched=True,first_different_action=None,first_different_frame=None,repeat_reason='loss',repeat_trace_sha256=digest))


@pytest.fixture
def data(tmp_path,monkeypatch):
    root=tmp_path;env={'entry':'gate_synthetic_v1','interface':{'state_sha256':'b'*64}}
    python=root/'pinned.txt';python.write_text('temporary synthetic test only')
    monkeypatch.setattr(adjudicate,'ROOT',root)
    monkeypatch.setitem(sys.modules,env['entry'],SimpleNamespace(interface_signature=lambda:SimpleNamespace(metadata=lambda:env['interface'])))
    subprocess.run(['git','init','-q',root],check=True)
    subprocess.run(['git','-C',root,'add','pinned.txt'],check=True)
    subprocess.run(['git','-C',root,'-c','user.name=QA','-c','user.email=qa@invalid.test','commit','-q','-m','synthetic'],check=True)
    commit=subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],text=True).strip()
    sample=json.loads(Path(gate.__file__).with_name('gate_suite.example.json').read_text())
    example='synthetic-case';sample.update(known_cases=[example],issue_ids=[],evidence_case_ids=[example],
        development_seed_sources=[ref(root,put(root/'known.json',{'seeds_u64':[99]}),pointer='/seeds_u64')])
    for j,v in enumerate(sample['native_slots']):v['folder']='native-'+str(j)
    suite=put(root/'suite.json',sample)
    old=root/'discover';old.mkdir();dplan=put(old/'manifest.json',dict(purpose='discovery',environment=env,jobs=[dict(index=0,seed=99,strategy='fixed')]))
    oldshard=shard(old/'shard-0000.jsonl.gz',[episode(99,'fixed')])
    dev=put(old/'RESULT.json',dict(completed=1,requested=1,manifest_sha256=gate.hashfile(dplan),shards={'shard-0000.jsonl.gz':oldshard}))
    n=put(root/'observed-original.json',{'actual':{'hp':9}});m=put(root/'observed-model.json',{'replayed':{'hp':9}})
    before=dict(seed=17,floor=2,act=1,room_type='MonsterRoom',relics=[{'id':'A','counter':1},{'id':'B','counter':0}],
                combat_state=dict(discard_pile=[{'uuid':'c1'},{'uuid':'c2'}],draw_pile=[],monsters=[{'id':'A','current_hp':10},{'id':'B','current_hp':10}]))
    after=dict(before,relics=[{'id':'A','counter':0},{'id':'B','counter':1}],combat_state=dict(discard_pile=[],draw_pile=before['combat_state']['discard_pile'],
               monsters=[{'id':'A','current_hp':6},{'id':'B','current_hp':7}]))
    origs={'before':before,'after':after,**{str(i):dict(before,act=i,floor=16*i,room_type='MonsterRoomBoss',
         combat_state=dict(monsters=[{'id':'CorruptHeart' if i==4 else 'Boss','current_hp':20}])) for i in range(1,5)}}
    gamefile=put(root/'native-packets.json',origs);sources={}
    for mechanism in gate.MECHANISMS:
        if mechanism.startswith('act'):sources[mechanism]={'before':ref(root,gamefile,pointer='/'+mechanism[3])}
        else:sources[mechanism]={'before':ref(root,gamefile,pointer='/before'),'after':ref(root,gamefile,pointer='/after')}
    case=put(root/'case.json',dict(id=example,edition=env['entry'],state_sha256=env['interface']['state_sha256'],complete=True,unresolved=[],
        mode='targeted_original',mechanisms=sorted(gate.MECHANISMS),mechanism_sources=sources,
        checks=[dict(name='hp',original=ref(root,n,pointer='/actual'),candidate=ref(root,m,pointer='/replayed'))]))
    issues=put(root/'issues.json',dict(inventory_complete=True,unclassified_occurrences=[],issues=[],occurrences=[]))
    dossier=put(root/'dossier.json',dict(edition=env['entry'],environment=env,suite_sha256=gate.hashfile(suite),issue_ledger=ref(root,issues),
        development_scan_complete=True,discovery_reports=[ref(root,dev)],case_receipts={example:ref(root,case)}))
    freeze=put(root/'freeze.json',dict(edition=env['entry'],environment=env,suite_sha256=gate.hashfile(suite),release_commit=commit,
        input_hashes={'pinned.txt':gate.hashfile(python)},gates={'release_files':{'pinned.txt':{'kind':'tracked','git_path':'pinned.txt'}}},created_utc='2020-01-01T00:00:00Z'))
    batch=root/'blind';batch.mkdir();stamps={s['index']:s['folder'] for s in sample['native_slots']};jobs=[];parts={};outcomes={'loss':10000};counts={}
    for block in range(100):
        segment=[]
        for i in range(block*100,(block+1)*100):
            strategy='native_transcript' if i in stamps else ('fixed','survival','explore')[i%3]
            seed=i+10000;job=dict(index=i,seed=seed,strategy=strategy);jobs.append(job);counts[strategy]=counts.get(strategy,0)+1
            row=episode(seed,strategy);segment.append(row)
            if i in stamps:
                folder=root/stamps[i];receipt=str(i).zfill(64);job['native_trace_sha256']=receipt
                put(folder/'START_INPUT.json',dict(seed_argument=None,freeze_sha256=gate.hashfile(freeze),launch_id=stamps[i],begun=1577836801))
                term=put(folder/'RESULT.json',dict(status='natural_terminal',freeze_sha256=gate.hashfile(freeze),terminal=dict(session='fixture',sequence=4,raw_hash=receipt)))
                put(folder/'FIRST_COMPARISON.json',dict(at=1577836804,original_result_sha256=gate.hashfile(term)))
                put(folder/'packets.jsonl',dict(session='fixture',sequence=4,raw_hash=receipt,at=1577836802))
                report=dict(passing_in_measured_scope=True,first_problem=None,naturally_replayed=True,checked_original_inputs=3,original_inputs=3,field_group_checks=12,distinct_checked_native_states=4,
                    seed=seed,journal_sha256=receipt,rows=[dict(status='executed',public_action=a) for a in row['actions']])
                put(folder/'synthetic-oracle.json',report);put(folder/'COMPARISON.json',report)
        name=f'shard-{block:04d}.jsonl.gz';parts[name]=shard(batch/name,segment)
    manifest=put(batch/'manifest.json',dict(purpose='acceptance',created='2020-01-01T00:00:05Z',freeze_sha256=gate.hashfile(freeze),environment=env,
        input_hashes={'pinned.txt':gate.hashfile(python)},jobs=jobs))
    put(batch/'RESULT.json',dict(completed=10000,requested=10000,actions=30000,max_floor=54,outcomes=outcomes,strategies=counts,first_issues={},stop_pages={},
        shards=parts,manifest_sha256=gate.hashfile(manifest)))
    # Original-to-model replay itself has a separate real 120-step regression.
    monkeypatch.setattr(adjudicate,'adjudicate',lambda folder,edition,dev:gate.read(folder/'synthetic-oracle.json'))
    return SimpleNamespace(root=root,freeze=freeze,manifest=manifest,suite=suite,dossier=dossier,
        run=lambda mode='train':gate.evaluate(root,suite,dossier,mode,freeze,manifest,root))


def test_complete_synthetic_gate_and_prefreeze_cannot_release_training(data):
    assert data.run()['training_allowed']
    pre=data.run('prefreeze');assert pre['ready_to_freeze'] and not pre['training_allowed']


@pytest.mark.parametrize('error',['corrupt','short','partial','repeated_seed','data_leak','repeat','wrong_transcript','wrong_edition','unresolved','missing_deep','open_case','different_original','original_before_freeze','late_original'])
def test_gate_rejects_missing_or_contradictory_evidence(data,error):
    root=data.root;batch=data.manifest.parent;result=gate.read(batch/'RESULT.json');plan=gate.read(data.manifest)
    if error=='corrupt':(batch/'shard-0000.jsonl.gz').write_bytes(b'broken')
    elif error=='short':result['completed']=9999
    elif error in ('repeated_seed','data_leak','wrong_edition'):
        if error=='data_leak':plan['jobs'][1]['seed']=99
        elif error=='repeated_seed':plan['jobs'][1]['seed']=plan['jobs'][2]['seed']
        else:plan['environment']['entry']='stale'
        put(data.manifest,plan);result['manifest_sha256']=gate.hashfile(data.manifest)
    elif error in ('partial','repeat','wrong_transcript','missing_deep'):
        count=100 if error=='missing_deep' else 1
        for b in range(count):
            name=f'shard-{b:04d}.jsonl.gz';part=batch/name
            records=[json.loads(l) for l in gzip.decompress(part.read_bytes()).splitlines()]
            if error=='partial':records[0]['incomplete_action_sets']=1
            elif error=='repeat':records[0]['determinism']['matched']=False
            elif error=='wrong_transcript':records[0]['actions'][0]=170
            else:
                for r in records:r['scene_counts']={'act1/INVALID/EVENT_SCREEN/NEOW_TALK':4}
            result['shards'][name]=shard(part,records)
    elif error=='unresolved':
        p=root/'issues.json';v=gate.read(p);v['unclassified_occurrences']=['unreviewed'];put(p,v)
        book=gate.read(data.dossier);book['issue_ledger']=ref(root,p);put(data.dossier,book)
    elif error=='open_case':
        p=root/'case.json';v=gate.read(p);v['complete']=False;put(p,v)
        book=gate.read(data.dossier);book['case_receipts']['synthetic-case']=ref(root,p);put(data.dossier,book)
    elif error=='different_original':
        path=root/'native-0/COMPARISON.json';v=gate.read(path);v['seed']=1;put(path,v)
    elif error=='original_before_freeze':
        path=root/'native-0/START_INPUT.json';v=gate.read(path);v['begun']=1;put(path,v)
    elif error=='late_original':
        path=root/'native-0/packets.jsonl';v=gate.read(path);v['at']=1577836810;put(path,v)
    put(batch/'RESULT.json',result)
    v=data.run();assert not v['training_allowed'] and v['blockers']

def test_dependency_binding_requires_real_commit_content(tmp_path):
    p=tmp_path/'game.jar';p.write_bytes(b'temporary pretend jar')
    pin=gate.hashfile(p)
    put(tmp_path/'package/locks.json',{'game':{'sha256':pin}})
    subprocess.run(['git','init','-q',tmp_path],check=True)
    subprocess.run(['git','-C',tmp_path,'add','package/locks.json'],check=True)
    subprocess.run(['git','-C',tmp_path,'-c','user.name=QA','-c','user.email=a@invalid.test','commit','-q','-m','fixture lock'],check=True)
    commit=subprocess.check_output(['git','-C',tmp_path,'rev-parse','HEAD'],text=True).strip()
    mapping=dict(kind='external_runtime',git_path='package/locks.json',sha256_pointer='/game/sha256')
    gate.validate_commit(tmp_path,commit,{'native/game.jar':pin},{'native/game.jar':mapping})
    with pytest.raises(ValueError,match='does not pin'):gate.validate_commit(tmp_path,commit,{'native/game.jar':'b'*64},{'native/game.jar':mapping})
    with pytest.raises(ValueError,match='must be tracked'):gate.validate_commit(tmp_path,commit,{'project.py':pin},{'project.py':mapping})
    with pytest.raises(ValueError,match='lacks tracked'):gate.validate_commit(tmp_path,commit,{'project.py':pin},{'project.py':dict(kind='tracked',git_path='absent.py')})

def test_alleged_boss_snapshot_and_two_passive_relics_do_not_count(data):
    base=data.root;game=gate.read(base/'native-packets.json')
    game['1']['room_type']='EventRoom'
    game['after']['relics']=game['before']['relics']
    p=put(base/'bad-evidence.json',game)
    with pytest.raises(ValueError,match='Wrong act'):
        gate.verify_mechanism(base,'act1_boss',dict(before=ref(base,p,pointer='/1')))
    with pytest.raises(ValueError,match='actually contribute'):
        gate.verify_mechanism(base,'combined_relics',dict(before=ref(base,p,pointer='/before'),after=ref(base,p,pointer='/after')))


def test_missing_gate_evidence_never_starts_process(tmp_path):
    result=gate.evaluate(tmp_path,tmp_path/'absent-suite',tmp_path/'absent-ledger','train')
    marker=tmp_path/'ran'
    argv=[sys.executable,'-c','from pathlib import Path; Path("ran").touch()']
    assert gate.dispatch(result,argv,tmp_path)==2 and not marker.exists()
    assert gate.dispatch(dict(blockers=[],training_allowed=False),argv,tmp_path)==2 and not marker.exists()
    assert gate.dispatch(dict(blockers=[],training_allowed=True),argv,tmp_path)==0 and marker.exists()
