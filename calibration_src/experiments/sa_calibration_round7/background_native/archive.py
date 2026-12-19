"""Create a portable, inspectable evidence bundle of original observations and typed inputs."""
import gzip
import io
from pathlib import Path
import tarfile
from .adjudicate import read
from .offscreen_probe import digest


def pack(folder,destination):
    seal=read(folder/'RESULT.json')
    if seal['status']!='natural_terminal':raise ValueError('Only sealed observations can be packed')
    start=read(folder/'START_INPUT.json')
    files={name:folder/name for name in ['START_INPUT.json','SEED.json','AUTOSAVE_SEED.json','wire.jsonl','packets.jsonl',
                                          'ACTIONS.jsonl','RESULT.json','COMPARISON.json',*seal['native_logs']]}
    for k,name in [('freeze','freeze-source'),('seed_inventory','prior-seeds.json')]:files[name]=Path(start[k])
    if (folder/'FIRST_COMPARISON.json').is_file():files['FIRST_COMPARISON.json']=folder/'FIRST_COMPARISON.json'
    temporary=destination.with_suffix('.partial')
    with temporary.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as zipped,tarfile.open(fileobj=zipped,mode='w|') as bag:
        for name,path in sorted(files.items()):
            data=path.read_bytes();entry=tarfile.TarInfo(name);entry.size=len(data);entry.mode=0o600
            bag.addfile(entry,io.BytesIO(data))
    temporary.replace(destination)
    return dict(file=destination.name,sha256=digest(destination),bytes=destination.stat().st_size,
                members={key:digest(path) for key,path in files.items()})


def portable_copy(original,destination):
    """Copy a sealed bundle; only two machine-specific pointers may change."""
    import hashlib
    import json
    from pathlib import PurePosixPath
    data={}
    with tarfile.open(original,'r:gz') as bag:
        for member in bag.getmembers():
            path=PurePosixPath(member.name)
            if not member.isfile() or path.is_absolute() or '..' in path.parts or member.name in data:
                raise ValueError('Invalid or duplicate member')
            data[member.name]=bag.extractfile(member).read()
    original_receipt=data['START_INPUT.json']
    start=json.loads(original_receipt);start['freeze']='freeze-source';start['seed_inventory']='prior-seeds.json'
    for name,pin in [('freeze-source',start['freeze_sha256']),('prior-seeds.json',start['seed_inventory_sha256'])]:
        if hashlib.sha256(data[name]).hexdigest()!=pin:raise ValueError('Packaged source disagrees with original pin')
    data['START_INPUT.json']=(json.dumps(start,indent=2)+'\n').encode()
    hashes={name:hashlib.sha256(content).hexdigest() for name,content in sorted(data.items())}
    proof=dict(format='r7-portable-native-evidence-v1',original_bundle_sha256=digest(original),
               original_start_receipt_sha256=hashlib.sha256(original_receipt).hexdigest(),
               portable_start_receipt_sha256=hashes['START_INPUT.json'],rewritten_keys=['freeze','seed_inventory'],
               members=hashes)
    data['PUBLICATION.json']=(json.dumps(proof,indent=2)+'\n').encode()
    temp=destination.with_suffix('.partial')
    with temp.open('wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as zipstream,tarfile.open(fileobj=zipstream,mode='w|') as bag:
        for name,content in sorted(data.items()):
            member=tarfile.TarInfo(name);member.size=len(content);member.mode=0o600;bag.addfile(member,io.BytesIO(content))
    temp.replace(destination)
    return proof
