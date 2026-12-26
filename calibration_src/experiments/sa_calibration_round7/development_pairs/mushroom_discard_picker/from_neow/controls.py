"""Save original decision candidates and their native packet hashes without entering the game process."""
import gzip,json,sys,time
from pathlib import Path
from .plan import HERE

def decision(msg,index):
    snap=msg['snapshot'];g=snap['raw']['game_state']
    if g['seed']!=4216759971218490079:raise ValueError('Wrong original game')
    return dict(index=index,session=snap['session'],sequence=snap['sequence'],packet=snap['raw_hash'],
                legal=msg['legal'],commands=msg['commands'])

def seal_exchange(folder,destination,journal):
    """Archive all actual command options before the private process directory is released."""
    evidence=[]
    for index,r in enumerate(journal):
        msg=json.loads((folder/f'request-{index}').read_bytes())
        row=decision(msg,index);before=r['before']
        assert (row['session'],row['sequence'],row['packet'])==(before['session'],before['sequence'],before['raw_hash'])
        evidence.append(row)
    destination.write_bytes(gzip.compress(json.dumps(evidence,separators=(',',':')).encode(),mtime=0))

def capture(folder,destination):
    evidence=[];deadline=time.monotonic()+1800
    while folder.is_dir() and len(evidence)<315 and time.monotonic()<deadline:
        path=folder/f'request-{len(evidence)}'
        if not path.is_file():time.sleep(.15);continue
        evidence.append(decision(json.loads(path.read_bytes()),len(evidence)))
    if not evidence:raise ValueError('No original decisions seen')
    destination.write_bytes(gzip.compress(json.dumps(evidence,separators=(',',':')).encode(),mtime=0))
    print(len(evidence),flush=True)
if __name__=='__main__':capture(Path(sys.argv[1]),HERE/sys.argv[2]/'CONTROL_CANDIDATES.json.gz')
