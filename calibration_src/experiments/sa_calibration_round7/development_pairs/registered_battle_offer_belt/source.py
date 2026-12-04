"""Recover d28's first incomplete combat card-offer menus and their exact natural inputs."""
from pathlib import Path
import gzip,json
from ..registered_rooms_and_boss_gifts import edition as parent
from ..registered_selection_controls import source as old
HERE=Path(__file__).resolve().parent
files=old.files
GAP='combat_offer_inventory_actions_unverified'
def cases():
    d,=(HERE.parent/'registered_rooms_and_boss_gifts'/'cohort'/parent.interface_signature().state_sha256).glob('*/routes')
    report=d.parent/'RESULT_0_of_1.json';refs={}
    if report.is_file():
        assert files.sha(report)==files.read(HERE.parent/'registered_rooms_and_boss_gifts/AUDIT_367.json')['report_sha256']
        refs={r['index']:r['record'] for r in files.read(report)['rows']};assert len(refs)==367
    out=[]
    for p in sorted(d.glob('*.json.gz')):
        r=json.loads(gzip.decompress(p.read_bytes()));row=r['row'];f=row['first_partial']
        if not f or f['after']['gaps']!=[GAP]:continue
        if refs:assert files.sha(p)==refs[r['identity']['job']['index']]
        n=f['step'];out.append(dict(index=r['identity']['job']['index'],job=r['identity']['job'],prefix=row['actions'][:n],source=files.sha(p),step=n))
    return out
def inspect(c):
    path=HERE/f"CASE_{c['index']}.json"
    if path.exists():return
    e,s,f=old.hand.replay(parent,c['job'],c['prefix'][:-1]);b=old.snapshot(e,f);f=old.hand.step(s,f,c['prefix'][-1]);a=old.snapshot(e,f)
    assert f.action_gaps==(GAP,) and not f.policy_mask
    names=e._source._backend.CARD_IDS
    opts=[names[int(q['parameters'][0])-1] for q in e._raw.choice_metadata['choices'] if q['kind_name']=='CARD']
    files.write(path,dict(**c,parent=parent.interface_signature().state_sha256,before=b,after=a,offer=opts,mask=old.hand.legal(f)))
    print(c['index'],[old.POTIONS.get(k) for k in b['belt'][:2]],opts,b['relics'],flush=True)
if __name__=='__main__':
    for case in cases():inspect(case)
