"""Record every residual menu on the original policies including its carried bottles and underlying rows."""
import gzip,json,sys
from . import source,edition
from ..registered_looter_bowl import capture as assets

def run(i):
    file=source.HERE/f'ROUTE_{i}.json.gz';whole=json.loads(gzip.decompress(file.read_bytes()))
    if not whole['incomplete_action_sets']:return
    e,s,f=source.replay(edition,source.case(i)['job'],[]);rows=[]
    for n,a in enumerate(whole['actions'],1):
        f=source.step(s,f,a)
        if f.action_gaps:
            b=e._raw.raw_base
            rows.append(dict(after=n,action=a,floor=b[3],page=f.page,scene=list(b[4:10]),legal=source.legal(f),gaps=list(f.action_gaps),
                        belt=[assets.POTIONS.get(int(x),'Potion Slot') for x in b[17:17+int(b[16])]],stats=list(b[:3]),
                        selection=e._raw.choice_metadata['selection'],choices=[(r['kind_name'],r['parameters'][:2]) for r in e._raw.choice_metadata['choices'] if r['legal']]))
    assert len(rows)==whole['incomplete_action_sets']
    source.campaign.write(source.HERE/f'REMAINING_{i}.json',dict(signature=edition.interface_signature().state_sha256,archive=source.campaign.sha(file),rows=json.loads(json.dumps(rows,default=dict))))
    print(i,[(r['after'],r['page'],r['belt']) for r in rows],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if len(sys.argv)>1 else source.CASES:run(i)
