"""Seal the first interrupted original separately from its explicit-seed full-game retry."""
import gzip
import io
import json
import tarfile
from pathlib import Path
from hashlib import sha256
from ... import campaign
from ...background_native import archive
from ...background_native.development_start import HERE as NATIVE
from ...background_native.offscreen_probe import digest,RETAIL
from . import prefix,observer

def initial_bundle(folder,output,expected_stop='unconfirmed_native_input'):
    start=campaign.read(folder/'START_INPUT.json')
    files={name:(folder/name).read_bytes() for name in ('AUTOSAVE_SEED.json','SEED.json','ACTIONS.jsonl','wire.jsonl','packets.jsonl','RESULT.json')}
    for p in (folder/'native_oracle').rglob('native_oracle.jsonl'):
        files[p.relative_to(folder).as_posix()]=p.read_bytes()
    assert expected_stop in ('unconfirmed_native_input','unsupported_or_error')
    assert campaign.read(folder/'RESULT.json')['status']==expected_stop
    assert start['original_game']==RETAIL and start['seed_argument'] is None
    for key,name in [('freeze','freeze-source'),('seed_inventory','prior-seeds.json')]:
        files[name]=Path(start[key]).read_bytes()
        assert sha256(files[name]).hexdigest()==start[key+'_sha256']
        start[key]=name
    files['START_INPUT.json']=(json.dumps(start,indent=2)+'\n').encode()
    receipt=dict(format='r7-interrupted-development-retail-v1',original_start_sha256=digest(folder/'START_INPUT.json'),
                 status=expected_stop,members={k:sha256(v).hexdigest() for k,v in files.items()})
    files['PUBLICATION.json']=(json.dumps(receipt,indent=2)+'\n').encode()
    with output.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as stream,tarfile.open(fileobj=stream,mode='w|') as bag:
        for name,body in sorted(files.items()):
            member=tarfile.TarInfo(name);member.size=len(body);member.mode=0o600
            bag.addfile(member,io.BytesIO(body))
    return digest(output)

def event_rows(first,second):
    result=[]
    for row in prefix.journal(second/'ACTIONS.jsonl')[81:85]:
        g=row['after']['raw']['game_state']
        result.append(dict(index=row['index'],command=row['command'],floor=g['floor'],screen=g['screen_type'],
            options=g.get('choice_list',[]),gold=g['gold'],hp=g['current_hp'],deck=len(g['deck']),
            doubt=sum(c['id']=='Doubt' for c in g['deck']),charges=next(r['counter'] for r in g['relics'] if r['id']=='Omamori')))
    assert [(r['gold'],r['deck'],r['doubt'],r['charges']) for r in result]==[(41,18,0,2),(41,18,0,2),(191,18,0,1),(191,18,0,1)]
    old='SETTLED_STATE_STOP unsupported_obtain_cancelled_at_construction'
    new='R7_OMAMORI_OBSERVED Doubt 2 1 deck=18'
    assert old in (first/'original.log').read_text() and new in (second/'original.log').read_text()
    return result

def seal():
    root=NATIVE/'development/random08'
    first,second=root/'recording',root/'charm01'
    match=prefix.audit(first,second)
    assert match['matching_actions']==83 and match['all_original_commands_and_states_matched']
    seed=campaign.read(first/'AUTOSAVE_SEED.json')
    replay_seed=campaign.read(second/'AUTOSAVE_SEED.json')
    assert seed['seed']==replay_seed['seed'] and seed['seed_set'] is False and replay_seed['seed_set'] is True
    pre=initial_bundle(first,root/'first83-portable.tar.gz')
    full=campaign.read(second/'COMPARISON.json')
    receipt=campaign.read(second/'RESULT.json')
    assert receipt['status']=='natural_terminal'
    g=receipt['terminal']['raw']['game_state']
    archive.pack(second,root/'retry-local.tar.gz')
    pub=archive.portable_copy(root/'retry-local.tar.gz',root/'retry-portable.tar.gz')
    campaign.write(root/'PUBLICATION.json',pub)
    report=dict(purpose='development',blank_seed=seed['seed'],replayed_seed_argument=campaign.read(second/'SEED.json')['seed_argument'],
                original_program=RETAIL,initial_capture=dict(package_sha256=pre,reason=campaign.read(first/'RESULT.json')['status'],actions=83),
                retry_package_sha256=digest(root/'retry-portable.tar.gz'),matching_prefix=match,serpent=event_rows(first,second),
                floor=g['floor'],hp=g['current_hp'],gold=g['gold'],end=g['screen_state'],
                original_inputs=full['original_inputs'],paired=full['checked_original_inputs'],field_checks=full['field_group_checks'],
                matched=full['passing_in_measured_scope'],first_problem=full['first_problem'],comparison_sha256=digest(second/'COMPARISON.json'))
    campaign.write(observer.HERE/'ORIGINAL8.json',report)
    print(report['floor'],report['original_inputs'],report['paired'],report['matched'],flush=True)
if __name__=='__main__':seal()
