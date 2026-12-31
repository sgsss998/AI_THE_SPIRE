"""Apply every original admission check with the action range and semantics from the frozen model contract."""
from argparse import ArgumentParser,REMAINDER
from importlib import import_module
from pathlib import Path
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..acceptance import gate as old
from ..double_split import coordinates
from . import geometry
require,u64,SHA,NATURAL=old.require,old.u64,old.SHA,old.NATURAL
read,hashfile,same,timestamp=old.read,old.hashfile,old.same,old.timestamp

def verify_extra(row,shape):
    if shape.actions==193:return
    require(row.get('model_interface')==dict(version=shape.version,actions=shape.actions,observation=shape.width),'Different frozen model geometry')
    positions=[(i,a) for i,a in enumerate(row['actions']) if a>=193]
    receipts=row.get('extended_actions')
    require(isinstance(receipts,list) and [(r['index'],r['action']) for r in receipts]==positions,'Absent or duplicated original-coordinate receipts')
    for r in receipts:
        require(SHA.fullmatch(r['source']) and SHA.fullmatch(r['after']) and r['source']!=r['after'],'No changed physical frame for extra input')
        addr=coordinates.decode(r['action'])
        if addr:
            require(shape.seven and (r['operation'],r['target'],r['item'])==(addr.kind,addr.target,addr.item) and addr.target==6,
                    'New control did not target the selectable final slime')
            actor=r['actor']
            require(len(actor)==7 and actor[0]==3 and actor[1]>0 and actor[2]>=actor[1] and actor[4:7]==[0,0,1],
                    'New target missing or retired')
        else:
            require(shape.actions==224 and r['action']==223 and r['operation']=='wait_escape' and r['ticks']>0 and r['next_ticks']==0,
                    'Unverified action outside physical-target vocabulary')

def verify_episode(row,job,shape):
    require((u64(row['seed']),row['strategy'])==(u64(job['seed']),job['strategy']),'Held-out job mismatch')
    require(row['reason'] in NATURAL,'No natural terminal')
    require(type(row['engine_floor']) is int and row['engine_floor']>=0 and row['summary_floor']==row['engine_floor'],'Missing or contradictory physical ending floor')
    if row['reason']=='heart_win':require(row['heart_killed'] is True,'Claimed a heart victory without killing the heart')
    if row['reason']=='act3_win':require(row['act3_cleared'] is True,'Claimed victory without clearing the third act')
    require(all(row[k] is None for k in ('first_issue','first_partial','first_semantic','stop','exception')),'Detected state, action, or transition gap')
    require(row['incomplete_action_sets']==0 and row['action_gap_counts']=={} and row['semantic_counts']=={} and row['cause']==[],'Unresolved partial action mask or semantic issue')
    require(SHA.fullmatch(row['trace_sha256']) and row['actions'] and all(type(a) is int and 0<=a<shape.actions for a in row['actions']),'Missing or invalid actual action trace')
    verify_extra(row,shape)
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
    from . import native as original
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
    sig=geometry.signature(import_module(dossier['edition']))
    require(sig.metadata()==dossier['environment']['interface'],'Installed model and frozen signature differ')
    shape=geometry.describe(sig)
    check=old.verify_episode if shape.actions==193 else lambda row,job:verify_episode(row,job,shape)
    return bind(old.training,verify_episode=check)(root,suite,dossier,development,freeze,manifest,release_repo,stats,native_check=native_check)
evaluate=bind(old.evaluate,training=training)
if __name__=='__main__':
    cli=ArgumentParser(description=__doc__);cli.add_argument('mode',choices=('prefreeze','train'))
    cli.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[3])
    cli.add_argument('--suite',type=Path,required=True);cli.add_argument('--dossier',type=Path,required=True)
    cli.add_argument('--freeze',type=Path);cli.add_argument('--manifest',type=Path);cli.add_argument('--release-repo',type=Path)
    cli.add_argument('--output',type=Path);cli.add_argument('--exec-training',nargs=REMAINDER);a=cli.parse_args()
    record=evaluate(a.project,a.suite,a.dossier,a.mode,a.freeze,a.manifest,a.release_repo)
    text=json.dumps(record,ensure_ascii=False,indent=2)+'\n'
    if a.output:a.output.write_text(text)
    print(text,end='');raise SystemExit(old.dispatch(record,a.exec_training,a.project))
