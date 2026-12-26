"""Replay a blank-seed run to Fierce Bash, then keep the original 13 HP or add 4 HP."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import sys
from ..registered_guardian_terminal import original as prior

HERE=Path(__file__).resolve().parent
ROOT=prior.campaign.files.HERE/'background_native/development/random15/recording'


def fixture():
    java=(prior.HERE/'Guardian.java').read_text()
    for old,new in [('currentHealth!=3','currentHealth!=13'),('currentBlock!=6','currentBlock!=20'),('turn!=9','turn!=8'),
                    ('m.currentHealth!=53','m.currentHealth!=119'),('m.nextMove!=4','m.nextMove!=2'),('hasPower("Sharp Hide")','hasPower("Mode Shift")')]:
        assert java.count(old)==1
        java=java.replace(old,new)
    return java


def run(delta):
    assert delta in (0,4)
    actions=ROOT/'ACTIONS.jsonl'
    rows=[json.loads(s) for s in actions.read_bytes().splitlines()]
    assert len(rows)==258 and rows[-1]['command']=='end'
    assert not prior.campaign.files.read(ROOT/'AUTOSAVE_SEED.json')['seed_set']
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(rows=rows[:-1],target=rows[-1]['before']['raw'],delta=delta,display=display)))
        return ['-Dr7.guardianEnd='+str(root),'-Dr7.guardianExtraHp='+str(delta)]
    java=fixture()
    signature=(prior.HERE.parent/'registered_fungi_wait/peer.py').read_text().split('def signature(raw):',1)[1].split('\ndef run(root):',1)[0]
    peer=(prior.thief.HERE/'peer.py').read_text().replace('# SHARED_SIGNATURE','def signature(raw):'+signature)
    peer=peer.replace("g['current_hp']!=1+cfg['delta']","g['current_hp']!=13+cfg['delta']").replace("c.get('turn',0)>2","c.get('turn',0)>8")
    peer=peer.replace('i+=1;deadline=time.monotonic()+90',"i+=1;deadline=time.monotonic()+150\n                if i%20==0:write('running')")
    with TemporaryDirectory() as t:
        tmp=Path(t);jf=tmp/'Guardian.java';jf.write_text(java);driver=tmp/'peer.py';driver.write_text(peer)
        result=prior.live.run(prior.campaign.files.read(ROOT/'RESULT.json')['seed'],'random15-guardian-bash-'+str(delta),[jf],driver,prepare)
        result.update(journal=prior.campaign.files.sha(actions),peer=prior.campaign.files.sha(driver))
    (HERE/f'RETAIL_plus{delta}.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
    print(delta,result['executed'],result['phases'][-1],flush=True)

if __name__=='__main__':
    for delta in map(int,sys.argv[1:]):run(delta)
