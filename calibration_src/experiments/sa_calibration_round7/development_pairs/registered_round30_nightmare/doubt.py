"""Observe the final Doubt automatic cast through natural death and a surviving health control."""
import gzip,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from .original import HERE,native
def run(delta):
    history_file=native.archive(30)/'ACTIONS.jsonl';rows=[json.loads(l) for l in history_file.read_bytes().splitlines()]
    assert len(rows)==119 and rows[-1]['command']=='end'
    code=Path(native.branch_peer.__file__).read_text()
    a=code.index('            if before is None:');b=code.index("    save('timed_out')",a)
    code=code[:a]+(HERE/'doubt_peer.inc').read_text()+'\n'+code[b:]
    code=code.replace('last=last,rows=[]','last=last,rows=[json.loads(l) for l in (root/"updates").read_text().splitlines()] if (root/"updates").exists() else []')
    def stage(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=rows[:-1],card=0,display=display,delta=delta)))
        return ['-Dr7.doubtwatch='+str(root),'-Dr7.doubtHp='+str(delta)]
    with TemporaryDirectory() as folder:
        peer=Path(folder)/'peer.py';peer.write_text(code)
        out=native.previous.live.run(rows[0]['before']['raw']['game_state']['seed'],f'nightmare30-doubt-{delta}',[HERE/'DoubtWatch.java'],peer,stage)
        out.update(journal=native.previous.campaign.files.sha(history_file),peer=native.previous.campaign.files.sha(peer),delta=delta)
    (HERE/f'ORIGINAL_doubt_{delta}.json.gz').write_bytes(gzip.compress(json.dumps(out).encode(),mtime=0))
    print(delta,out['status'],len(out['rows']),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,(0,8)))
