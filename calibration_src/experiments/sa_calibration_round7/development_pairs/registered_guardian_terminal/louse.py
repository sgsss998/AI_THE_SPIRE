"""Observe the dying red louse while each other louse, decision and random stream is held fixed."""
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from ..event_deck_selection import live
from .original import HERE,ROOT,campaign

BASE=HERE.parent/'registered_fungi_wait'
def run():
    journal=ROOT/'ACTIONS.jsonl';rows=[json.loads(z) for z in journal.read_bytes().splitlines()[:107]]
    assert [(x['id'],x['current_hp']) for x in rows[104]['after']['raw']['game_state']['combat_state']['monsters']]==[
        ('FuzzyLouseNormal',0),('FuzzyLouseNormal',16),('FuzzyLouseNormal',12)]
    def prepare(folder,display):
        (folder/'plan').write_text(json.dumps(dict(records=rows,display=display)))
        return ['-Dr7.fungihold='+str(folder)]
    old=(BASE/'Observe.java').read_text()
    java=old.replace('ms.size()!=2','ms.size()!=3').replace('FungiBeast','FuzzyLouseNormal').replace(
        'ms.get(1).currentHealth>0','!ms.get(2).id.equals("FuzzyLouseNormal")||ms.get(0).currentHealth>0')
    native=(BASE/'peer.py').read_text().replace('sent>=98','sent>=104').replace('(99,100)','(106,107)').replace('if sent==100','if sent==107').replace("['actors'][1]","['actors'][0]").replace("['monsters'][1]","['monsters'][0]")
    with TemporaryDirectory() as t:
        folder=Path(t);observer=folder/'Observe.java';observer.write_text(java)
        peer=folder/'peer.py';peer.write_text(native)
        data=live.run(campaign.files.read(ROOT/'RESULT.json')['seed'],'random14-red-louse-hold',[observer],peer,prepare)
        data.update(journal=campaign.files.sha(journal),peer=campaign.files.sha(peer),template=campaign.files.sha(BASE/'Observe.java'))
    path=HERE/'RETAIL_louse_hold.json.gz';path.write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
    print(data['holds'],len(data['updates']),flush=True)

if __name__=='__main__':run()
