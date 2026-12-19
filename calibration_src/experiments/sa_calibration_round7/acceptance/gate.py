"""Verify the evidence for freezing a candidate and releasing it for large-scale training."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

SHA=re.compile(r'[0-9a-f]{64}')
NATURAL={'loss','act3_win','heart_win'}
MECHANISMS={'act1_boss','act2_boss','act3_boss','act4_heart','shuffle','multi_target','combined_relics'}


def read(path):
    return json.loads(path.read_text())


def hashfile(path):
    hasher=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1<<20),b''):hasher.update(block)
    return hasher.hexdigest()


def require(condition,message):
    if not condition:raise ValueError(message)


def local(root,name):
    require(isinstance(name,str) and not Path(name).is_absolute(),'Expected a project-relative file')
    path=(root/name).resolve()
    require(path.is_relative_to(root.resolve()),'Evidence path outside project')
    return path


def artifact(root,ref):
    file=local(root,ref['path'])
    require(SHA.fullmatch(ref['sha256']) and file.is_file() and hashfile(file)==ref['sha256'],'Evidence digest mismatch: '+ref['path'])
    return file


def timestamp(value):
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    require(parsed.tzinfo is not None,'Unqualified timestamp')
    return parsed.timestamp()


def u64(seed):
    require(type(seed) is int and -(1<<63)<=seed<(1<<64),'Invalid 64-bit seed')
    return seed%(1<<64)


def pointer(doc,path):
    if path=='':return doc
    require(isinstance(path,str) and path.startswith('/'),'Invalid JSON pointer')
    for key in path[1:].split('/'):
        key=key.replace('~1','/').replace('~0','~')
        doc=doc[int(key)] if isinstance(doc,list) else doc[key]
    return doc


def same(a,b):
    return json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False)


def parse_suite(s):
    required={'schema','acceptance_games','native_slots','minimum_natural_episodes_by_act','minimum_native_mechanisms',
              'required_strategies','known_cases','issue_ids','development_seed_sources','evidence_case_ids'}
    require(set(s)==required and s['schema']=='r7-training-gate-v1','Unsupported or incomplete suite')
    require(s['acceptance_games']==10000,'Exactly 10000 unseen simulation runs are required')
    slots=s['native_slots'];require(isinstance(slots,list) and len(slots)>=3,'At least three preregistered original runs are required')
    indices=[item['index'] for item in slots];names=[item['folder'] for item in slots]
    require(len(set(indices))==len(indices) and all(type(i) is int and 0<=i<10000 for i in indices),'Invalid preregistered indices')
    require(len(names)==len(set(names)) and all(isinstance(name,str) and name for name in names),'Run directories must be registered once')
    for key,keys in [('minimum_natural_episodes_by_act',{'act1','act2','act3','act4'}),('minimum_native_mechanisms',MECHANISMS)]:
        limits=s[key];require(set(limits)==keys and all(type(v) is int and v>0 for v in limits.values()),'Missing or zero coverage threshold: '+key)
    sets={}
    for name in ('required_strategies','known_cases','issue_ids','evidence_case_ids'):
        a=s[name];require(isinstance(a,list) and len(a)==len(set(a)) and all(isinstance(k,str) and k for k in a),'Duplicate/invalid suite identifiers: '+name)
        sets[name]=set(a)
    require({'fixed','survival','explore','native_transcript'}<=sets['required_strategies'],'Missing a baseline or native transcript strategy')
    require(sets['known_cases'] and sets['evidence_case_ids'] and s['development_seed_sources'],'Missing development evidence registry')
    require(sets['known_cases']<=sets['evidence_case_ids'],'Permanent regression missing from evidence suite')
    return s


def seeds_from_sources(root,suite):
    history=set()
    for source in suite['development_seed_sources']:
        doc=read(artifact(root,source));values=pointer(doc,source['pointer'])
        require(isinstance(values,list) and values,'Empty registered seed inventory')
        history.update(u64(r[source['seed_key']] if source.get('seed_key') else r) for r in values)
    return history


def existing_development(root):
    """Cross-check the declared inventory against historical R4/R6 and all on-disk R7 campaigns."""
    ex=root/'experiments';seeds=set()
    for manifest in (ex/'sa_calibration_round7/runs').glob('*/manifest.json'):
        batch=read(manifest)
        if batch.get('purpose','discovery')!='acceptance':seeds.update(u64(job['seed']) for job in batch['jobs'])
    base=ex/'sa_calibration_round6'
    for file,key,field in [(base/'fresh/SEEDS_BEFORE.json','seeds_u64',None),(base/'regression/RESULT.json','records','seed')]:
        if file.exists():seeds.update(u64(row[field] if field else row) for row in read(file)[key])
    for number in (4,6):
        f=ex/f'sa_calibration_round{number}/fresh/SEED.json'
        if f.is_file():seeds.add(u64(read(f)['signed']))
    return seeds


def artifact_values(root,ref):
    return pointer(read(artifact(root,ref)),ref['pointer'])


def game_observation(root,ref):
    data=artifact_values(root,ref)
    for key in ('raw','payload','game_state'):
        if key in data:data=data[key]
    require(isinstance(data,dict) and type(data['act']) is int and type(data['seed']) is int, 'Missing original game identity')
    return data


def verify_mechanism(root,name,witness):
    before=game_observation(root,witness['before'])
    combat=before.get('combat_state') or {}
    monsters=combat.get('monsters',[])
    alive=[(i,m) for i,m in enumerate(monsters) if m['current_hp']>0 and not m.get('is_gone') and not m.get('half_dead')]
    if name in ('act1_boss','act2_boss','act3_boss','act4_heart'):
        require(before['act']==int(name[3]) and before['room_type']=='MonsterRoomBoss' and alive,'Wrong act, room or missing live boss')
        if name=='act4_heart':
            require(any(m['id'] in ('CorruptHeart','Corrupt Heart') for _,m in alive),'No living Corrupt Heart in original capture')
        return
    after=game_observation(root,witness['after'])
    require((before['seed'],before['floor'],before['act'])==(after['seed'],after['floor'],after['act']),'Original mechanism observations belong to different floors or games')
    changed=after.get('combat_state') or {}
    if name=='shuffle':
        old={c['uuid'] for c in combat['discard_pile']};new={c['uuid'] for c in changed['draw_pile']}
        require(len(old&new)>=2,'Missing multiple physical cards returning from the original discard pile to the new draw pile')
    elif name=='multi_target':
        require(len(alive)>=2,'Multi-target evidence lacks two simultaneously legal enemy targets')
        if 'invocation' in witness:
            inv=artifact_values(root,witness['invocation'])
            require(inv['source']=='AbstractPlayer.useCard' and inv['target']['status']=='matched_by_object_identity','Missing independent original card target')
            i=inv['target']['monster_position']['index']
            require(any(j==i and m['id']==inv['target']['id'] for j,m in alive),'Wrong physical target')
        else:
            later=changed['monsters']
            require(sum(i<len(later) and m['id']==later[i]['id'] and m['current_hp']>later[i]['current_hp'] for i,m in alive)>=2,'Original attack did not damage multiple live enemies')
    elif name=='combined_relics':
        old={r['id']:r['counter'] for r in before['relics']};new={r['id']:r['counter'] for r in after['relics']}
        changed_relics={k for k in old.keys()&new.keys() if old[k]!=new[k]}
        if 'triggered' in witness:
            for ref in witness['triggered']:
                event=artifact_values(root,ref)
                require(event.get('triggered') is True and event['relic_id'] in old and event.get('hook') and event.get('effect'),
                        'Relic callback lacks a physical relic and observed applied effect')
                changed_relics.add(event['relic_id'])
        require(len(changed_relics)>=2,'Two relics must actually contribute to the same observed transition')


def preflight(root,suite,dossier,stats):
    signature=dossier['environment']['interface']['state_sha256']
    require(SHA.fullmatch(signature) and dossier['edition']==dossier['environment']['entry'],'Development candidate identity is incomplete')
    require(dossier['suite_sha256']==stats['suite_sha256'],'Development dossier references a different suite')
    development=seeds_from_sources(root,suite)
    require(existing_development(root)<=development,'Registered inventory omits known development seeds')
    stats['development_seed_count']=len(development)
    ledger=read(artifact(root,dossier['issue_ledger']))
    require(ledger['inventory_complete'] is True and not ledger['unclassified_occurrences'],'Discovery ledger is incomplete or unclassified')
    ids=ledger['issues'];require(len({r['id'] for r in ids})==len(ids) and {r['id'] for r in ids}==set(suite['issue_ids']),'Different issue inventory')
    cases=dossier['case_receipts']
    require(set(cases)==set(suite['evidence_case_ids']),'Missing or unexpected case receipts')
    by_mode={'natural_original':Counter(),'targeted_original':Counter(),'directed_retail_rule':Counter(),'permanent_regression':Counter()}
    audited=0
    for case_id,ref in cases.items():
        case=read(artifact(root,ref))
        require(case['id']==case_id and case['edition']==dossier['edition'] and case['state_sha256']==signature,'Regression or coverage evidence from a different edition')
        require(case['complete'] is True and not case['unresolved'] and case['checks'],'Incomplete case: '+case_id)
        mode=case['mode'];require(mode in by_mode,'Unrecognized evidence mode: '+str(mode))
        for item in case['checks']:
            original=artifact_values(root,item['original']);candidate=artifact_values(root,item['candidate'])
            require(item['original']['path']!=item['candidate']['path'],'Same file cannot independently prove original and model behavior')
            require(original is not None and same(original,candidate),'Original/model mismatch in '+case_id+' / '+item['name'])
            audited+=1
        tags=case['mechanisms'];require(len(tags)==len(set(tags)) and set(tags)<=MECHANISMS,'Unknown mechanism')
        if tags:
            require(mode!='permanent_regression','Only independent original evidence may count toward game mechanisms')
            sources=case['mechanism_sources']
            require(set(sources)==set(tags),'Mechanism names lack independent original provenance')
            for mechanism in tags:verify_mechanism(root,mechanism,sources[mechanism])
            by_mode[mode].update(tags)
    for r in ids:
        require(r['status'] in ('fixed','verified_presentation_only') and r['case_ids'] and set(r['case_ids'])<=set(suite['known_cases']),'Unfixed, unexplained, or untested historical issue: '+r['id'])
    require(dossier['development_scan_complete'] is True,'Discovery scan has not finished')
    reports=dossier['discovery_reports'];require(reports,'Missing discovery reports')
    occurrences=set();candidate_checks=0;current_anomalies=set()
    for ref in reports:
        report=read(artifact(root,ref))
        require(report['requested']==report['completed']>0 and report['shards'],'Development batch incomplete')
        f=artifact(root,ref);manifest=f.parent/'manifest.json'
        require(hashfile(manifest)==report['manifest_sha256'],'Development manifest changed')
        plan=read(manifest);require(plan['purpose'] in ('discovery','development-replay'),'Acceptance sample listed as development')
        current=plan['environment']['interface']['state_sha256']==signature
        if current:candidate_checks+=1
        jobs=plan['jobs'];seen=0
        for name,pin in sorted(report['shards'].items()):
            part=artifact(f.parent,dict(path=name,sha256=pin))
            with gzip.open(part,'rt') as stream:
                for line in stream:
                    row=json.loads(line);job=jobs[seen];seen+=1
                    require((row['seed'],row['strategy'])==(job['seed'],job['strategy']) and u64(row['seed']) in development,'Missing or mismatched development seed')
                    if row['reason'] not in NATURAL or any(row[key] for key in ('first_issue','first_partial','first_semantic','semantic_counts','action_gap_counts','incomplete_action_sets','stop','exception')) or not row['determinism']['matched']:
                        occurrence=(report['manifest_sha256'],job['index'],row['trace_sha256']);occurrences.add(occurrence)
                        if current:current_anomalies.add(occurrence)
        require(seen==len(jobs)==report['completed'],'Development shard count mismatch')
    accounted={(r['manifest_sha256'],r['index'],r['trace_sha256']) for r in ledger['occurrences']
               if r['issue_ids'] and set(r['issue_ids'])<=set(suite['issue_ids'])}
    require(candidate_checks>0,'No completed development campaign ran the candidate named in the dossier')
    types={r['id']:r['status'] for r in ids}
    for hit in ledger['occurrences']:
        if (hit['manifest_sha256'],hit['index'],hit['trace_sha256']) in current_anomalies:
            require(all(types.get(k)=='verified_presentation_only' for k in hit['issue_ids']),'Current candidate still reproduces a substantive development issue')
    require(accounted==occurrences,'Discovered anomalies do not match classified, fixed occurrences')
    total=sum(by_mode.values(),Counter())
    for label,count in suite['minimum_native_mechanisms'].items():
        require(total[label]>=count,'Missing independently paired original mechanism: '+label)
    stats.update(old_cases=len(suite['known_cases']),old_issues=len(ids),independently_checked_values=audited,
                 classified_development_occurrences=len(occurrences),original_coverage={k:dict(v) for k,v in by_mode.items()})
    return development


def validate_commit(repo,commit,inputs,releases):
    require(re.fullmatch('[0-9a-f]{40}',commit),'Invalid release commit')
    proc=subprocess.run(['git','-C',str(repo),'rev-parse','--verify',commit+'^{commit}'],capture_output=True,text=True)
    require(proc.returncode==0 and proc.stdout.strip()==commit,'Frozen release commit is absent from the release checkout')
    require(set(releases)==set(inputs),'Every pinned local input needs an explicit release mapping')
    cache={}
    for name,item in releases.items():
        git_path=item['git_path'];relative=Path(git_path)
        require(isinstance(git_path,str) and not relative.is_absolute() and '..' not in relative.parts and ':' not in git_path,'Invalid frozen repository path')
        if git_path not in cache:
            blob=subprocess.run(['git','-C',str(repo),'cat-file','blob',commit+':'+git_path],capture_output=True)
            require(blob.returncode==0,'Frozen commit lacks tracked input or dependency manifest: '+git_path)
            cache[git_path]=blob.stdout
        payload=cache[git_path]
        if item['kind']=='tracked':
            require(set(item)=={'kind','git_path'} and hashlib.sha256(payload).hexdigest()==inputs[name],'Committed source differs: '+name)
        elif item['kind']=='external_runtime':
            require(set(item)=={'kind','git_path','sha256_pointer'},'Invalid external dependency mapping')
            path=Path(name)
            require(path.suffix in ('.jar','.dylib','.so','.dll','.jmod','.bin','.pyd') or path.name in ('java','javac'),
                    'First-party sources must be tracked directly: '+name)
            pin=pointer(json.loads(payload),item['sha256_pointer'])
            require(isinstance(pin,str) and SHA.fullmatch(pin) and pin==inputs[name],'Tracked dependency lock does not pin the installed binary: '+name)
        else:raise ValueError('Unknown frozen input type: '+str(item['kind']))


def verify_episode(row,job):
    require((u64(row['seed']),row['strategy'])==(u64(job['seed']),job['strategy']),'Held-out job mismatch')
    require(row['reason'] in NATURAL,'No natural terminal')
    require(type(row['engine_floor']) is int and row['engine_floor']>=0 and row['summary_floor']==row['engine_floor'],'Missing or contradictory physical ending floor')
    if row['reason']=='heart_win':require(row['heart_killed'] is True,'Claimed a heart victory without killing the heart')
    if row['reason']=='act3_win':require(row['act3_cleared'] is True,'Claimed victory without clearing the third act')
    require(all(row[k] is None for k in ('first_issue','first_partial','first_semantic','stop','exception')),'Detected state, action, or transition gap')
    require(row['incomplete_action_sets']==0 and row['action_gap_counts']=={} and row['semantic_counts']=={} and row['cause']==[],'Unresolved partial action mask or semantic issue')
    require(SHA.fullmatch(row['trace_sha256']) and row['actions'] and all(type(a) is int and 0<=a<193 for a in row['actions']),'Missing or invalid actual action trace')
    repeat=row['determinism']
    require(repeat['checked'] is True and repeat['matched'] is True and repeat['repeat_reason']==row['reason']
            and repeat['repeat_trace_sha256']==row['trace_sha256'] and repeat['first_different_frame'] is None
            and repeat['first_different_action'] is None,'Deterministic repeat was absent or failed')
    scene=row['scene_counts']
    require(type(scene) is dict and scene and all(type(cnt) is int and cnt>0 for cnt in scene.values())
            and sum(scene.values())==len(row['actions'])+1,'Incomplete per-decision scene counts')
    acts={key.split('/',1)[0] for key in scene}
    require(acts<={'act1','act2','act3','act4'} and 'act1' in acts and any(key.startswith('act1/INVALID/EVENT_SCREEN/NEOW_') for key in scene),'Episode lacks a natural Neow first-act start')
    last=max(int(a[-1]) for a in acts)
    require(acts=={f'act{i}' for i in range(1,last+1)},'Declared acts do not form a continuous natural route')
    return acts


def validate_original(folder,edition,freeze,job,actions):
    from ..background_native import adjudicate as original
    start=read(folder/'START_INPUT.json');result=read(folder/'RESULT.json')
    require(not start.get('development_archive') and start['seed_argument'] is None,'Native comparison used a historical or explicit seed')
    require(hashfile(freeze)==start['freeze_sha256']==result['freeze_sha256'],'Native sample from another freeze')
    proof=read(folder/'FIRST_COMPARISON.json')
    require(proof['original_result_sha256']==hashfile(folder/'RESULT.json'),'Unsealed native original')
    end=result['terminal'];terminal_time=None
    with (folder/'packets.jsonl').open() as stream:
        for line in stream:
            packet=json.loads(line)
            if (packet['session'],packet['sequence'])==(end['session'],end['sequence']):
                require(packet['raw_hash']==end['raw_hash'] and terminal_time is None,'Terminal packet changed or duplicated')
                terminal_time=packet['at']
    require(terminal_time is not None and proof['at']>=terminal_time,'Simulation comparison predates the actual original terminal observation')
    archive=read(folder/'COMPARISON.json')
    independent=original.adjudicate(folder,edition,False)
    require(same(archive,independent),'Stored native comparison does not match independent recomputation')
    require(independent['passing_in_measured_scope'] is True and not independent['first_problem']
        and independent['naturally_replayed'] is True and independent['checked_original_inputs']==independent['original_inputs']>0,
        'Unexplained substantive native state, action, or terminal difference')
    require(independent['field_group_checks']>0 and independent['distinct_checked_native_states']>0,'No native fields measured')
    require(job['strategy']=='native_transcript' and u64(job['seed'])==independent['seed'],'Selected held-out job is not this original transcript')
    actual=[]
    for row in independent['rows']:
        if row['status']=='executed':actual.append(row['public_action'])
        elif row['status']!='presentation_ack':raise ValueError('Unresolved native step in trace')
        actual.extend(item[1] for item in row.get('incidental_actions',[]))
    require(actual==actions,'Held-out simulator did not execute the same actual original action sequence')
    require(job['native_trace_sha256']==independent['journal_sha256'],'Native transcript was not pinned in the held-out job')
    return dict(seed=independent['seed'],launch_id=start['launch_id'],original_steps=independent['original_inputs'],
                replay_actions=len(actual),field_groups=independent['field_group_checks'],
                original_begun=start['begun'],original_terminal=terminal_time,first_comparison=proof['at'])


def training(root,suite,dossier,development,freeze,manifest,release_repo,stats,native_check=validate_original):
    from ..background_native.adjudicate import validate_freeze
    frozen=read(freeze);plan=read(manifest)
    edition=validate_freeze(freeze,manifest)
    require(same(frozen['environment'],dossier['environment']) and edition==dossier['edition']
            and frozen['suite_sha256']==stats['suite_sha256'],'Frozen environment or suite disagrees with preflight')
    validate_commit(release_repo,frozen['release_commit'],frozen['input_hashes'],frozen['gates']['release_files'])
    require(plan['purpose']=='acceptance' and not plan.get('replay_cohort')
        and plan['freeze_sha256']==hashfile(freeze),'Test is a development cohort or lacks the actual freeze digest')
    freeze_time=timestamp(frozen['created_utc']);registered=timestamp(plan['created'])
    require(registered>=freeze_time,'Held-out manifest predates freeze')
    jobs=plan['jobs'];seeds={u64(job['seed']) for job in jobs}
    require(len(jobs)==len(seeds)==suite['acceptance_games'] and [job['index'] for job in jobs]==list(range(len(jobs))),'Held-out batch must contain 10000 ordered distinct seeds')
    require(not (seeds&development),'Development seeds leaked into held-out batch')
    require(set(job['strategy'] for job in jobs)>=set(suite['required_strategies']),'Required play styles were not all exercised')
    slots={r['index']:r for r in suite['native_slots']}
    require({j['index'] for j in jobs if j['strategy']=='native_transcript'}==set(slots),'Unexpected or absent native transcript slots')
    folder=manifest.parent;result=read(folder/'RESULT.json');shards=result['shards']
    require(result['requested']==result['completed']==len(jobs) and result['manifest_sha256']==hashfile(manifest),'Partial or wrong manifest result')
    require(set(shards)=={f'shard-{i:04d}.jsonl.gz' for i in range((len(jobs)+99)//100)},'Missing/extra held-out shard')
    natural=Counter();acts=Counter();styles=Counter();native_jobs={};seen=total_actions=highest=0
    for name,pin in sorted(shards.items()):
        part=artifact(folder,dict(path=name,sha256=pin))
        block=0
        with gzip.open(part,'rt') as stream:
            for line in stream:
                require(seen<len(jobs),'Unexpected extra episode')
                row=json.loads(line);job=jobs[seen]
                try:reached=verify_episode(row,job)
                except (KeyError,ValueError,TypeError,IndexError) as error:raise ValueError(f'Held-out index {seen}: {error}') from error
                for act in reached:acts[act]+=1
                natural[row['reason']]+=1;styles[row['strategy']]+=1;total_actions+=len(row['actions']);highest=max(highest,row['engine_floor'])
                if seen in slots:native_jobs[seen]=(job,row['actions'])
                block+=1;seen+=1
        require(block==100,'Incorrect number of rows in a held-out shard')
    require(seen==len(jobs) and dict(natural)==result['outcomes'] and dict(styles)==result['strategies']
            and result['first_issues']=={} and result['stop_pages']=={} and result['actions']==total_actions and result['max_floor']==highest,'Held-out summary disagrees with individual episodes')
    stats.update(independent_simulations=seen,natural_endings=dict(natural),natural_reach=dict(acts),strategies=dict(styles))
    for act,limit in suite['minimum_natural_episodes_by_act'].items():
        require(acts[act]>=limit,'Insufficient natural late-game coverage: '+act)
    originals=[]
    for idx,entry in slots.items():
        original=native_check(local(root,entry['folder']),edition,freeze,*native_jobs[idx])
        require(freeze_time<=original['original_begun']<=original['original_terminal']<=registered,'Original seed was not independently started after freeze and before manifest')
        require(original['first_comparison']>=original['original_begun'],'Original comparison predates original start')
        originals.append(dict(index=idx,**original))
    require(len({r['launch_id'] for r in originals})==len(originals),'Counted the same original session twice')
    stats['paired_fresh_originals']=originals


def evaluate(root,suite_path,dossier_path,mode,freeze=None,manifest=None,release_repo=None):
    stats={};reasons=[]
    try:
        root=root.resolve(strict=True);suite=parse_suite(read(suite_path));stats['suite_sha256']=hashfile(suite_path)
        book=read(dossier_path)
        if mode not in ('prefreeze','train'):raise ValueError('Unsupported gate mode')
        previous=preflight(root,suite,book,stats)
        if mode=='train':
            require(all((freeze,manifest,release_repo)),'Training gate requires the frozen release, completed manifest and release checkout')
            training(root,suite,book,previous,freeze,manifest,release_repo,stats)
    except (OSError,ValueError,TypeError,KeyError,IndexError,AssertionError,ImportError,RuntimeError) as err:
        reasons.append(type(err).__name__+': '+str(err))
    return dict(mode=mode,ready_to_freeze=not reasons,training_allowed=mode=='train' and not reasons,blockers=reasons,evidence=stats)


def dispatch(report,command,project):
    if report['blockers'] or (command and not report['training_allowed']):return 2
    return subprocess.run(command,cwd=project,check=False).returncode if command else 0


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('mode',choices=['prefreeze','train']);args.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[3])
    args.add_argument('--suite',type=Path,required=True);args.add_argument('--dossier',type=Path,required=True)
    args.add_argument('--freeze',type=Path);args.add_argument('--manifest',type=Path);args.add_argument('--release-repo',type=Path)
    args.add_argument('--output',type=Path)
    args.add_argument('--exec-training',nargs=argparse.REMAINDER,help='Optional trainer and arguments; executed only after passed training gate')
    cli=args.parse_args();report=evaluate(cli.project,cli.suite,cli.dossier,cli.mode,cli.freeze,cli.manifest,cli.release_repo)
    text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if cli.output:cli.output.write_text(text)
    print(text,end='',flush=True);raise SystemExit(dispatch(report,cli.exec_training,cli.project))
