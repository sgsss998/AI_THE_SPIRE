"""Measure the same corpse lifecycle on the dead green louse during the independent twelfth game."""
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from ..event_deck_selection import live
from ..registered_family_candidate import campaign

HERE=Path(__file__).resolve().parent
SIBLING=HERE.parent/'registered_fungi_wait'

def run():
    root=campaign.files.HERE/'background_native/development/random12/recording'
    path=root/'ACTIONS.jsonl'
    assert campaign.files.sha(path)==campaign.files.read(root/'RESULT.json')['trace_sha256']
    rows=[json.loads(x) for x in path.read_bytes().splitlines()[:100]]
    monsters=rows[98]['after']['raw']['game_state']['combat_state']['monsters']
    assert [(m['id'],m['current_hp']) for m in monsters]==[('FuzzyLouseNormal',15),('FuzzyLouseDefensive',0)]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(records=rows,display=display)))
        return ['-Dr7.fungihold='+str(root)]
    template=(SIBLING/'Observe.java').read_text()
    source=template.replace('floorNum!=7','floorNum!=5').replace('ms.get(0).id.equals("FungiBeast")','ms.get(0).id.equals("FuzzyLouseNormal")').replace('ms.get(1).id.equals("FungiBeast")','ms.get(1).id.equals("FuzzyLouseDefensive")')
    assert source!=template and 'FungiBeast' not in source
    seed=campaign.files.read(root/'SEED.json')['seed']
    with TemporaryDirectory() as temp:
        java=Path(temp)/'Observe.java';java.write_text(source)
        doc=live.run(seed,'random12-louse-hold',[java],SIBLING/'peer.py',prepare)
    doc.update(trace=campaign.files.sha(path),peer=campaign.files.sha(SIBLING/'peer.py'),
               observer_template=campaign.files.sha(SIBLING/'Observe.java'))
    dest=HERE/'RETAIL_louse_wait.json.gz'
    dest.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    print(doc['holds'],len(doc['updates']),flush=True)

if __name__=='__main__':run()
