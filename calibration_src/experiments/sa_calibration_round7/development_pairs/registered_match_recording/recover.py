"""Keep the stopped and uninterrupted originals distinct and compare a seeded retry as such."""
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import tarfile
from types import SimpleNamespace

from ...background_native import adjudicate as native
from ..registered_combat_and_merchant_gifts import edition
from ..registered_emerald_comparison.archive import NAMES
from ..registered_rewards_and_guardian.originals import suite
from .run import bind,fresh,HERE

FOLDER=fresh.HERE/'development'/'random18'

def canonical(row):
    def strip(value):
        if isinstance(value,list):return [strip(v) for v in value]
        if isinstance(value,dict):return {k:strip(v) for k,v in value.items() if k!='uuid'}
        return value
    def view(snap):
        g=snap['raw']['game_state']
        return strip({k:g.get(k) for k in ('floor','act','class','ascension_level','seed','gold','current_hp','max_hp',
            'room_type','screen_type','screen_state','choice_list','deck','relics','potions','combat_state','map')})
    return row['command'],view(row['before']),view(row['after'])

def prefix(a,b):
    left=native.rows(FOLDER/a/'ACTIONS.jsonl')
    right=native.rows(FOLDER/b/'ACTIONS.jsonl')
    first_command=None
    first_state=None
    for i,(old,new) in enumerate(zip(left,right),1):
        c,l0,l1=canonical(old);d,r0,r1=canonical(new)
        if c!=d and first_command is None:first_command=i
        if first_state is None:
            for phase,v,w in (('before',l0,r0),('after',l1,r1)):
                fields=[k for k in v if v[k]!=w[k]]
                if fields:
                    first_state=dict(index=i,phase=phase,fields=fields)
                    break
    return dict(first=a,second=b,compared=min(len(left),len(right)),first_different_command=first_command,
                first_different_state=first_state)

def archive(name):
    root=FOLDER/name
    declaration=native.read(root/'START_INPUT.json')
    result=native.read(root/'RESULT.json')
    saved=native.read(root/'AUTOSAVE_SEED.json')
    assert saved['seed_set']==(name!='recording') and saved['seed']==result['seed']
    observer,=root.glob('native_oracle/*/native_oracle.jsonl')
    files={k:(root/k).read_bytes() for k in NAMES}
    files[str(observer.relative_to(root))]=observer.read_bytes()
    if (root/'CORPSE_WAIT.jsonl').exists():
        files['CORPSE_WAIT.jsonl']=(root/'CORPSE_WAIT.jsonl').read_bytes()
    for key in ('freeze','seed_inventory'):
        content=Path(declaration[key]).read_bytes()
        assert sha256(content).hexdigest()==declaration[key+'_sha256']
        declaration[key]='inputs/'+key+'.json'
        files[declaration[key]]=content
    files['START_INPUT.json']=(json.dumps(declaration,indent=2)+'\n').encode()
    journal=native.rows(root/'ACTIONS.jsonl')
    assert [r['index'] for r in journal]==list(range(1,result['actions']+1))
    if result['status']=='natural_terminal':
        native.check_original(root,dev=saved['seed_set'])
    else:
        assert result['status'] in ('unsupported_or_error','original_board_settled')
        wire=native.rows(root/'wire.jsonl')
        commands=[r['command'] for r in wire if r['command'].split()[0] not in ('ready','state','start')]
        assert commands==[r['command'] for r in journal]
        packets=native.rows(root/'packets.jsonl')
        native.bind_native(journal,{(p['session'],p['sequence']):p for p in packets},[observer],declaration['launch_id'])
        if result['status']=='original_board_settled':
            files['BOARD_WAIT.jsonl']=(root/'BOARD_WAIT.jsonl').read_bytes()
    dest=HERE/f'ORIGINAL18_{name}.tar.gz'
    for k,content in files.items():
        if any(path in content for path in (b'/Users/',b'/private/tmp/',b'/private/var/',b'/Volumes/')):
            raise ValueError('Machine path in '+k)
    with dest.open('wb') as raw,gzip.GzipFile(fileobj=raw,filename='',mode='wb',mtime=0) as compressed:
        with tarfile.open(fileobj=compressed,mode='w|') as tar:
            for k,content in sorted(files.items()):
                member=tarfile.TarInfo(k);member.size=len(content);tar.addfile(member,BytesIO(content))
    with tarfile.open(dest) as t:
        assert {m.name:sha256(t.extractfile(m).read()).hexdigest() for m in t}=={k:sha256(v).hexdigest() for k,v in files.items()}
    g=journal[-1]['after']['raw']['game_state']
    return dict(capture=name,original_game=declaration['original_game'],seed=saved['seed'],seed_set=saved['seed_set'],
                launch_id=declaration['launch_id'],original_status=result['status'],steps=len(journal),floor=g['floor'],
                hp=g['current_hp'],reason=result.get('cause'),journal_sha256=native.digest(root/'ACTIONS.jsonl'),
                archive_sha256=native.digest(dest))

def compare(name,runtime=edition,output=HERE):
    root=FOLDER/name
    initial=native.read(root/'START_INPUT.json')
    assert initial.get('development_archive')=='random18' and native.read(root/'AUTOSAVE_SEED.json')['seed_set']
    original=suite(runtime,output).run.__globals__['compare']
    build=original.__globals__['build']
    def historical(checks_for_tenth):
        assert not checks_for_tenth
        implementation=build(False)
        def adjudicate(folder,version,earlier_sample):
            if folder!=root or earlier_sample or version!=runtime.__name__:raise ValueError('Unexpected retry identity')
            return implementation.adjudicate(folder,version,True)
        return SimpleNamespace(adjudicate=adjudicate)
    result=bind(original,build=historical)(root,18)
    assert result['development_replay'] and result['original_inputs']==native.read(root/'RESULT.json')['actions']
    encoded=json.dumps(result,ensure_ascii=False,separators=(',',':')).encode()
    full=output/f'REPLAY18_{name}.json.gz'
    full.write_bytes(gzip.compress(encoded,mtime=0))
    return {**{k:result[k] for k in ('seed','original_inputs','checked_original_inputs','field_group_checks','first_problem',
                                      'passing_in_measured_scope','terminal_pairs','last_decision_pair')},
            'interface':runtime.interface_signature().state_sha256,'full_sha256':native.digest(full)}

if __name__=='__main__':
    import sys
    if sys.argv[1]=='archive':
        for n in sys.argv[2:]:
            output=archive(n)
            (HERE/f'ARCHIVE18_{n}.json').write_text(json.dumps(output,indent=2)+'\n')
            print(n,output['steps'],output['original_status'],flush=True)
    else:
        n=sys.argv[1]
        result=dict(replay=compare(n),prefixes=[prefix(a,n) for a in ('recording','match01')])
        (HERE/f'COMPARISON18_{n}.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result['replay']['checked_original_inputs'],result['replay']['first_problem'],flush=True)
