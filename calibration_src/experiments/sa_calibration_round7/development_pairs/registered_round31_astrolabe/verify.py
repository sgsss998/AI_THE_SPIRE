"""Check seeded retry against the stopped original and archive both independently."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip,json,tarfile
from ..registered_match_recording import recover as historical
from ..registered_emerald_comparison.archive import NAMES
from .run import HERE,SOURCE

def archive(root,label):
    native=historical.native
    launch=native.read(root/'START_INPUT.json')
    observer,=root.glob('native_oracle/*/native_oracle.jsonl')
    source={n:(root/n).read_bytes() for n in NAMES}
    source[str(observer.relative_to(root))]=observer.read_bytes()
    for k in ('freeze','seed_inventory'):
        body=Path(launch[k]).read_bytes()
        assert sha256(body).hexdigest()==launch[k+'_sha256']
        launch[k]='inputs/'+k+'.json';source[launch[k]]=body
    source['START_INPUT.json']=json.dumps(launch,indent=2).encode()
    assert all(not any(s in b for s in (b'/Users/',b'/private/tmp/',b'/Volumes/',b'/private/var')) for b in source.values())
    dest=HERE/('ORIGINAL31_'+label+'.tar.gz')
    with dest.open('wb') as stream,gzip.GzipFile(fileobj=stream,filename='',mode='wb',mtime=0) as packed:
        with tarfile.open(fileobj=packed,mode='w|') as tar:
            for name,data in sorted(source.items()):
                item=tarfile.TarInfo(name);item.size=len(data);tar.addfile(item,BytesIO(data))
    with tarfile.open(dest) as tar:
        assert {m.name:tar.extractfile(m).read() for m in tar}==source
    return dict(archive=dest.name,sha256=native.digest(dest),actions=native.digest(root/'ACTIONS.jsonl'),
                seed_set=native.read(root/'AUTOSAVE_SEED.json')['seed_set'])

def verify(attempt):
    native=historical.native;target=HERE/'runs'/attempt
    rows,calls,meta=native.check_original(target,dev=True)
    old=native.rows(SOURCE/'ACTIONS.jsonl')
    assert not native.read(SOURCE/'AUTOSAVE_SEED.json')['seed_set']
    assert meta['seed']==native.read(SOURCE/'RESULT.json')['seed']
    old_snapshot=lambda r:r['raw']['game_state']
    first_command=first_state=None
    different_fields={}
    for i,(a,b) in enumerate(zip(old,rows),1):
        ac,ab,az=historical.canonical(a);bc,bb,bz=historical.canonical(b)
        if ac!=bc and first_command is None:first_command=i
        for phase,left,right in (('before',ab,bb),('after',az,bz)):
            fields=[k for k in left if left[k]!=right[k]]
            for field in fields:
                stats=different_fields.setdefault(field,dict(first_step=i,snapshots=0))
                stats['snapshots']+=1
            if fields and not first_state:first_state=dict(index=i,phase=phase,fields=fields)
    assert len(old)==330 and len(rows)>330 and first_command is None
    original_grid=[old_snapshot(r['before'])['screen_state'] for r in old[-2:]]
    assert [len(r['selected_cards']) for r in original_grid]==[0,1]
    assert original_grid[0]['cards'][10]['uuid']==original_grid[1]['selected_cards'][0]['uuid']
    assert not old_snapshot(old[-1]['after'])['screen_state']['selected_cards']
    selected=[]
    for r in rows[330:]:
        b=old_snapshot(r['before']);a=old_snapshot(r['after'])
        if b['screen_type']!='GRID' or b['floor']!=17:break
        old_grid=b['screen_state']
        if r['command'].startswith('choose '):
            card=old_grid['cards'][int(r['command'].split()[1])]
            assert card['uuid'] not in [x['uuid'] for x in old_grid['selected_cards']]
            selected.append(dict(step=r['index'],uuid=card['uuid'],id=card['id'],slot=r['aid']-110))
    assert len(selected)==len({s['uuid'] for s in selected})==3
    first=old_snapshot(rows[330]['before']);end=old_snapshot(rows[selected[-1]['step']-1]['after'])
    before_deck={c['uuid']:(c['id'],c['upgrades']) for c in first['deck']}
    after_deck={c['uuid']:(c['id'],c['upgrades']) for c in end['deck']}
    assert {s['uuid'] for s in selected}==before_deck.keys()-after_deck.keys()
    gained=[dict(uuid=u,id=c,upgrades=h) for u,(c,h) in after_deck.items() if u not in before_deck]
    assert len(gained)==3 and all(x['upgrades']==1 for x in gained)
    assert all(before_deck[k]==after_deck[k] for k in before_deck.keys()&after_deck.keys())
    final=old_snapshot(rows[-1]['after'])
    known=native.rows(SOURCE/'packets.jsonl')
    observer,=SOURCE.glob('native_oracle/*/native_oracle.jsonl')
    native.bind_native(old,{(x['session'],x['sequence']):x for x in known},[observer],native.read(SOURCE/'START_INPUT.json')['launch_id'])
    result=dict(source_archive=archive(SOURCE,'stopped'),retry_archive=archive(target,attempt),seed=meta['seed'],
                actions=len(rows),old_actions=len(old),prefix_commands=330,first_different_command=first_command,
                first_different_state=first_state,prefix_differences=different_fields,first_new_policy_step=331,
                original_grid_card=original_grid[0]['cards'][10]['id'],
                selected=selected,gained=gained,terminal={k:final[k] for k in ('floor','act','current_hp','max_hp','gold','screen_state')})
    (HERE/'VERIFIED.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['actions'],result['terminal'],result['first_different_state'])

if __name__=='__main__':
    import sys
    verify(sys.argv[1])
