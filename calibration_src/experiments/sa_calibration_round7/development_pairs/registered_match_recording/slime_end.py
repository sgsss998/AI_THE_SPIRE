"""Change only HP on the last original turn and record the seven bodies after every physical change."""
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
import gzip
import json
from ..registered_guardian_terminal import original as guardian
from . import recover

def capture(extra):
    path=recover.FOLDER/'slimes02'/'ACTIONS.jsonl'
    rows=recover.native.rows(path)
    assert len(rows)==290 and rows[-1]['command']=='end'
    target=rows[-1]['before']['raw']
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(rows=rows[:-1],target=target,delta=extra,display=display)))
        return ['-Dr7.slimeEnd='+str(root),'-Dr7.slimeExtraHp='+str(extra)]
    signatures=(guardian.HERE.parent/'registered_fungi_wait/peer.py').read_text()
    signature=signatures.split('def signature(raw):',1)[1].split('\ndef run(root):',1)[0]
    template=(guardian.thief.HERE/'peer.py').read_text()
    peer=template.replace('# SHARED_SIGNATURE','def signature(raw):'+signature).replace("c.get('turn',0)>2","c.get('turn',0)>11")
    marker="            if i<len(rows):"
    assert peer.count(marker)==1 and rows[45]['index']==46 and rows[46]['before']['raw']['game_state']['choice_list']==['leave']
    # The original itself closes the final board. The headless control may never publish its animation packet.
    peer=peer.replace(marker,"""            if i==45:
                if signature(q)!=signature(rows[46]['before']['raw']):continue
                if q['game_state']['screen_state'].get('event_id')!='Match and Keep!' or q['game_state']['choice_list']!=['leave']:continue
                i+=1
"""+marker)
    with TemporaryDirectory() as folder:
        root=Path(folder);driver=root/'peer.py';driver.write_text(peer)
        data=guardian.live.run(target['game_state']['seed'],f'random18-seven-end-{extra}',
                         [recover.HERE/'SlimeTurn.java'],driver,prepare)
        data.update(source_journal=recover.native.digest(path),peer=recover.native.digest(driver))
    assert data['status']=='settled' and data['executed']==289 and data['fixed']['game_state']['current_hp']==1+extra
    data.update(last_source_index=289,issued_prefix_commands=288,animation_ack_omitted=46,
                original_no_input_control=recover.native.digest(recover.HERE/'ORIGINAL18_last_auto.tar.gz'))
    archive=recover.HERE/f'SLIME_TURN_extra{extra}.json.gz'
    archive.write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
    print(extra,data['after']['game_state']['current_hp'],len(data['phases']),flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(capture,(0,14)))
