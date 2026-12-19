"""Archive the first different frontier on the unchanged registered routes after Bell."""
import gzip,json
from . import source,edition

def run(i):
    path=source.HERE/f'ROUTE_{i}.json.gz';r=json.loads(gzip.decompress(path.read_bytes()))
    e,s,f=source.replay(edition,source.record(i)['job'],r['actions'][:-1])
    v=f.state.vector;before=dict(page=f.page,legal=source.legal(f),stats=v[:6],gaps=f.action_gaps)
    a=r['actions'][-1];f=source.step(s,f,a);out=source.snap(e,f)
    raw=e._source._current
    out['raw_choices']=json.loads(json.dumps(list(raw.choice_metadata.get('choices',[])),default=dict));out['room_state']=list(f.state.vector[6:16])
    source.campaign.write(source.HERE/f'NEXT_{i}.json',dict(index=i,signature=edition.interface_signature().state_sha256,route=source.campaign.sha(path),before=before,trigger=a,after=out))
    print(i,out['page'],out['room_state'],out['offers'],flush=True)
if __name__=='__main__':
    for i in (3515,4151):run(i)
