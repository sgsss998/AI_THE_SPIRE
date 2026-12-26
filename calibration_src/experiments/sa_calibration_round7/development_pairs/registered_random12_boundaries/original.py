"""Replay an actual unseeded original journal, then test one button or observe a no-input interval."""
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from ..event_deck_selection import live
from ..registered_family_candidate import campaign

HERE=Path(__file__).resolve().parent
PLAN={'event_use':(90,'potion use 1'),'event_discard':(90,'potion discard 1'),
      'map_use':(91,'potion use 1'),'map_discard':(91,'potion discard 1'),
      'green_wait':(234,None),'ordinary_discard':(88,'potion discard 1'),
      'give_card':(89,'choose 1'),'attack':(89,'choose 2'),
      'green_leave':(234,'proceed'),'strike_corpse':(99,'play 3 1'),'strike_living':(99,'play 3 0')}

def run(label):
    kind=label.removeprefix('repeat_')
    count,button=PLAN[kind]
    source=campaign.files.HERE/'background_native/development/random12/recording'
    trace=source/'ACTIONS.jsonl';r=campaign.files.read(source/'RESULT.json')
    assert r['trace_sha256']==campaign.files.sha(trace)
    records=[json.loads(x) for x in trace.read_bytes().splitlines()[:count]]
    signed=campaign.files.read(source/'AUTOSAVE_SEED.json');assert not signed['seed_set']
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(records=records,display=display,button=button)))
        return ['-Dr7.originaltiming='+str(root/'updates'),
                '-Dr7.watchFloor='+str(records[-1]['after']['raw']['game_state']['floor'])]
    helper=(HERE/'peer.py').read_text()
    sibling=HERE.parent/'registered_fungi_wait/peer.py'
    common=sibling.read_text().split('def signature(raw):',1)[1].split('\ndef run(root):',1)[0]
    helper=helper.replace('# SHARED_SIGNATURE', 'def signature(raw):'+common)
    with TemporaryDirectory() as tmp:
        peer=Path(tmp)/'peer.py';peer.write_text(helper)
        observer=Path(tmp)/'Watch.java';observer.write_bytes((HERE/'Watch.java').read_bytes())
        doc=live.run(signed['seed'],'random12-'+label,[observer],peer,prepare)
        doc['executed_peer']=campaign.files.sha(peer)
    doc.update(at=count,button=button,archive=campaign.files.sha(trace),peer=campaign.files.sha(HERE/'peer.py'),
               shared_signature=campaign.files.sha(sibling))
    target=HERE/f'RETAIL_{label}.json.gz';target.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    print(label,len(doc['updates']),doc.get('response'),flush=True)

if __name__=='__main__':
    import sys
    for label in sys.argv[1:]:run(label)
