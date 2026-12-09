"""Read the three living/retired Sentry objects on a fatal turn and a surviving control."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
from ..registered_guardian_terminal import original as baseline
from .original import native,HERE


def fixture():
    java=(baseline.HERE/'Guardian.java').read_text()
    replacements=[
        ('floorNum!=16','floorNum!=14'),
        ('monsters.size()!=1','monsters.size()!=3'),
        ('if(!m.id.equals("TheGuardian"))return;',
         'for(AbstractMonster z: AbstractDungeon.getCurrRoom().monsters.monsters)if(!z.id.equals("Sentry"))return;'),
        ('currentHealth!=3 || AbstractDungeon.player.currentBlock!=6','currentHealth!=4 || AbstractDungeon.player.currentBlock!=5'),
        ('turn!=9 || m.currentHealth!=53 || m.nextMove!=4 || !m.hasPower("Sharp Hide")',
         'turn!=15 || m.currentHealth!=45 || m.nextMove!=3 || !m.hasPower("Weakened") || AbstractDungeon.getCurrRoom().monsters.monsters.get(1).currentHealth!=11 || !AbstractDungeon.getCurrRoom().monsters.monsters.get(2).isDeadOrEscaped()'),
        ('JsonObject q=new JsonObject();','JsonObject q=new JsonObject();\n'+(HERE/'SentryTurn.inc').read_text()),
    ]
    for source,target in replacements:
        assert java.count(source)==1
        java=java.replace(source,target)
    return java


def run(delta):
    path=HERE/f'SENTRIES_plus{delta}.json.gz'
    if path.exists() and json.loads(gzip.decompress(path.read_bytes()))['status']=='settled':
        return
    journal=native.archive(22)/'ACTIONS.jsonl'
    rows=[json.loads(line) for line in journal.read_bytes().splitlines()]
    assert len(rows)==255 and rows[-1]['command']=='end'
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(rows=rows[:-1],target=rows[-1]['before']['raw'],delta=delta,display=display)))
        return ['-Dr7.guardianEnd='+str(root),'-Dr7.guardianExtraHp='+str(delta)]
    signature=(baseline.HERE.parent/'registered_fungi_wait/peer.py').read_text().split('def signature(raw):',1)[1].split('\ndef run(root):',1)[0]
    template=(baseline.thief.HERE/'peer.py').read_text().replace('# SHARED_SIGNATURE','def signature(raw):'+signature)
    template=template.replace("g['current_hp']!=1+cfg['delta']","g['current_hp']!=4+cfg['delta']").replace("c.get('turn',0)>2","c.get('turn',0)>15")
    with TemporaryDirectory() as temp:
        root=Path(temp);java=root/'Guardian.java';java.write_text(fixture())
        peer=root/'peer.py';peer.write_text(template)
        doc=baseline.live.run(rows[0]['before']['raw']['game_state']['seed'],'random22-sentries-'+str(delta),[java],peer,prepare)
        doc.update(journal=baseline.campaign.files.sha(journal),driver=baseline.campaign.files.sha(peer),observer=baseline.campaign.files.sha(java))
    dest=path if doc.get('status')=='settled' else path.with_name('ATTEMPT_'+path.name)
    dest.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    print(delta,doc.get('status'),doc.get('executed'),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,(0,4)))
