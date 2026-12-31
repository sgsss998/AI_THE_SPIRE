"""Choose an actual shop reward and wait for the paid item, deck and belt to settle."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
import sys
from .original import HERE, source, bind

ACTIONS = """            if len(rows)>=2:
                bought=cfg['plan'][1].split(':',1)[1]
                if bought not in dict(state['relics']):continue
                if len(rows)==2:
                    if page!='COMBAT_REWARD' or 'choose' not in commands or len(choices)!=5:continue
                    cmd='choose '+str(GROUP);label='choose_reward'
                elif len(rows)==3 and bought=='Orrery':
                    if page!='CARD_REWARD' or 'choose' not in commands:continue
                    cmd='choose '+str(PICK);label='take_card'
                else:
                    if page!='COMBAT_REWARD':continue
                    previous_rewards=rows[2]['shop']['rewards'];current=state['shop']['rewards']
                    if len(current)==len(previous_rewards) and time.monotonic()-issued<5:continue
                    if bought=='Orrery' and len(state['deck'])!=len(rows[2]['deck'])+1:continue
                    if time.monotonic()-issued<2:continue
                    rows.append(dict(state,label='outcome'));return save('settled')
                issued=time.monotonic()
                rows.append(dict(state,label=label,cmd=cmd));previous=state;save('running');print(cmd,flush=True)
                deadline=time.monotonic()+60;continue
"""

def run(index,group,pick):
    def record(seed,label,java,peer,prepare):
        text=peer.read_text().replace("page not in ('SHOP_SCREEN','SHOP_ROOM')",
                                     "page not in ('SHOP_SCREEN','SHOP_ROOM','COMBAT_REWARD','CARD_REWARD')")
        marker="            if state==previous:continue"
        assert text.count(marker)==1
        with TemporaryDirectory() as tmp:
            driver=Path(tmp)/'peer.py'
            driver.write_text(text.replace(marker,ACTIONS.replace('GROUP',str(group)).replace('PICK',str(pick))+marker))
            doc=source.live.run(seed,label+'-claim-'+str(group)+'-'+str(pick),java,driver,prepare)
            doc['claim_driver']=source.files.sha(driver)
            return doc
    with TemporaryDirectory() as tmp:
        root=Path(tmp);(root/'Inventory.inc').write_bytes((source.HERE/'Inventory.inc').read_bytes())
        bind(source.run,HERE=root,live=SimpleNamespace(run=record))(index,9)
        path=root/f'RETAIL_{index}_slot9.json.gz'
        doc=json.load(gzip.open(path))
        assert doc['status']=='settled' and doc['rows'][-1]['label']=='outcome'
        (HERE/f'CLAIM_{index}_{group}_{pick}.json.gz').write_bytes(path.read_bytes())
        r=doc['rows'][-1];print(index,r['gold'],len(r['deck']),r['belt'],len(r['choices']),flush=True)
if __name__=='__main__':
    for spec in sys.argv[1:]:
        run(*map(int,spec.split(':')))
