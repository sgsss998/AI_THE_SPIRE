"""Seal the public evidence files. Verify digests, local-path absence and receipt counts before publishing."""
from hashlib import sha256
from pathlib import Path
import argparse,json
from . import positions

def document():
    root=positions.HERE;files={}
    for p in sorted(root.rglob('*')):
        if not p.is_file() or '__pycache__' in p.parts or p.name=='PUBLIC_FILES.json':continue
        if p.suffix not in {'.py','.java','.md','.json'}:raise ValueError('Unexpected public artifact '+p.name)
        data=p.read_bytes()
        if any(token in data for token in (b'/Users'+b'/',b'/private/'+b'tmp/')):raise ValueError('Machine-specific absolute path in '+p.name)
        if p.suffix=='.json':json.loads(data)
        files[p.relative_to(root).as_posix()]=sha256(data).hexdigest()
    required={'SUMMARY.json','PARITY.json','NEGATIVE.json','NATURAL.json','followup/DETAILS.json','followup/6585.json','followup/README.md'}
    if not required<=files.keys():raise ValueError('Unfinished report')
    for kind,size in [('CASE_',38),('RETAIL_',38),('BRANCHES_',38),('NATURAL_',38),('CONTROL_',4)]:
        if sum(n.startswith(kind) and n.endswith('.json') for n in files)!=size:raise ValueError('Unexpected case count for '+kind)
    return dict(schema='silent-r7-matching-evidence-v1',scope='development original positions and model continuations',
                sorted_file_count=len(files),files=files)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--write',action='store_true');args=cli.parse_args()
    dest=positions.HERE/'PUBLIC_FILES.json';doc=document()
    if args.write:
        if dest.exists():raise FileExistsError(dest)
        positions.campaign.write(dest,doc)
    else:
        if json.loads(dest.read_bytes())!=doc:raise ValueError('Evidence file changed')
    print(doc['sorted_file_count'],sha256(dest.read_bytes()).hexdigest(),flush=True)
