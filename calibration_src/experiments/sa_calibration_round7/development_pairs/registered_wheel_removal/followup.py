"""Record the remaining actionable F27 warning from the same registered full trajectory."""
import gzip,json
from . import source,edition

def run():
    doc=source.campaign.read(source.HERE/'NATURAL.json')
    route=json.loads(gzip.decompress((source.HERE/'ROUTE.json.gz').read_bytes()))
    problem=doc['first_partial'];j=problem['step'];acts=route['actions'];job,_=source.inputs()
    e,s,f=source.replay(edition,job,acts[:j-1])
    def snap():
        r=source.bell.snap(e,f);r.pop('pools');r['scene']=f.state.vector[6:10]
        r['choices']=json.loads(json.dumps(list(e._source._current.choice_metadata.get('choices',[])),default=dict))
        return r
    before=snap();a=acts[j-1];f=source.step(s,f,a);after=snap()
    if not f.action_gaps:
        before=after;a=acts[j];f=source.step(s,f,a);after=snap()
    assert f.action_gaps and int(f.state.vector[3])==27 and source.legal(f)
    source.campaign.write(source.HERE/'REMAINING_REWARD.json',dict(signature=edition.interface_signature().state_sha256,
        source=source.campaign.sha(source.HERE/'ROUTE.json.gz'),step=j,trigger=a,before=before,after=after))
    print(j,after['belt'],after['offers'],after['gaps'],flush=True)
if __name__=='__main__':run()
