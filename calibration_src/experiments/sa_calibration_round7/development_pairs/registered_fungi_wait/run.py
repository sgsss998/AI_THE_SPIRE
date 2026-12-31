import gzip,json
from pathlib import Path
from ..event_deck_selection import live
from ... import campaign
HERE=Path(__file__).resolve().parent
def run():
    p=HERE.parent.parent/'background_native/development/random11/recording'
    native=campaign.read(p/'RESULT.json');archive=p/'ACTIONS.jsonl';rows=[json.loads(x) for x in archive.read_text().splitlines()][:100]
    assert native['trace_sha256']==campaign.sha(archive) and rows[98]['index']==99
    signed=campaign.read(p/'SEED.json')['seed'];seed=signed
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(records=rows,display=display)))
        return ['-Dr7.fungihold='+str(root)]
    doc=live.run(seed,'random11-natural-fungus-hold',[HERE/'Observe.java'],HERE/'peer.py',prepare)
    doc.update(trace=campaign.sha(archive),initial_seed=signed,peer=campaign.sha(HERE/'peer.py'))
    path=HERE/'ORIGINAL.json.gz';path.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    print(doc['holds'],len(doc['updates']),flush=True)
if __name__=='__main__':run()
