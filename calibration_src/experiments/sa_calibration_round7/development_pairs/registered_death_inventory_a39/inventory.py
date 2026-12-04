from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip,json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_remaining_deaths import capture as previous
from ..registered_courier_and_combat_rewards import edition
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'registered_courier_and_combat_rewards'
def jobs():
    audit=previous.d.read(SRC/'AUDIT_367.json');sig=edition.interface_signature().state_sha256
    assert audit['signature']==sig
    return [(p,j,previous.d.sha(p)) for p in sorted((SRC/'cohort'/sig/audit['runner']/'routes').glob('*.json.gz'))
            if (j:=json.loads(gzip.decompress(p.read_bytes())))['row']['first_partial'] and
            (j['row']['first_partial']['after']['gaps'] or [''])[0]=='death_boundary_unknown']
def one(t):
    return bind(previous.capture,edition=edition,HERE=HERE)(t)
def run():
    selected=jobs();assert len(selected)==35
    ordered=sorted(selected,key=lambda x:(x[1]['identity']['job']['index'] not in (1826,4568,6058,5809,5886,6362,6743,8853),x[1]['identity']['job']['index']))
    with ProcessPoolExecutor(2) as pool:
        states=list(pool.map(one,[(p,d,j['identity']['job']['index']) for p,j,d in ordered]))
    old=previous.d.read(previous.HERE/'INVENTORY_36.json')
    sig=edition.interface_signature().state_sha256
    by_idx={z['index']:z for z in states}
    src={z['index']:z for z in old['states']}
    rows=[]
    for p,j,d in selected:
        i=j['identity']['job']['index'];s=by_idx[i]
        cur=HERE/'states'/sig/f'{i:04}.json.gz';oldpath=previous.HERE/'states'/old['signature']/f'{i:04}.json.gz'
        new=json.loads(gzip.decompress(cur.read_bytes()));prior=json.loads(gzip.decompress(oldpath.read_bytes()))
        assert new['source_route']==d and new['signature']==sig
        rows.append(dict(**s,previous_stop=src[i]['old'],identical_inputs=new['inputs']==prior['inputs'],physical=previous.d.sha(cur),source=d))
    previous.d.write(HERE/'INVENTORY.json',dict(signature=sig,runner=previous.d.read(SRC/'AUDIT_367.json')['runner'],
        original_audit=previous.d.sha(SRC/'AUDIT_367.json'),source_paths=len(ordered),states=rows))
if __name__=='__main__':run()
