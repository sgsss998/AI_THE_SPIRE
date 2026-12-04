from pathlib import Path
import gzip,json,sys,tarfile
from ..event_deck_selection import live
from ..registered_death_queue_families import survey
from .real import HERE
def run(slot):
    archive=HERE.parent/'registered_emerald_comparison'/'ORIGINAL_RANDOM17.tar.gz'
    with tarfile.open(archive) as pack:rows=[json.loads(s) for s in pack.extractfile('ACTIONS.jsonl')][:115]
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=rows,card=slot,display=display)));return []
    record=live.run(625662349076933944,'random17-spore-card-'+str(slot),[],HERE/'branch_peer.py',setup)
    record.update(slot=slot,source_archive=survey.d.sha(archive),peer=survey.d.sha(HERE/'branch_peer.py'))
    (HERE/f'ORIGINAL_CARD_{slot}.json.gz').write_bytes(gzip.compress(json.dumps(record).encode(),mtime=0))
    print(slot,record['prefix'],record['after']['game_state']['screen_type'],flush=True)
if __name__=='__main__':
    for n in sys.argv[1:]:run(int(n))
