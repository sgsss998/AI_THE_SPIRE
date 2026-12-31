import gzip,json
from .source import HERE,io,parent,edition,replay,step,assets
from ...development_rewards.encounters.session import enemy_receipt


def run():
    path=parent.HERE/'ROUTE.json.gz';route=json.load(gzip.open(path,'rt'));actions=route['actions'];job,_=parent.inputs()
    e,s,f=replay(edition,job,actions[:325]);record=None
    for j,a in enumerate(actions[325:357],326):
        raw=f.state.vector;words=assets.rng(e) if raw[7] and raw[3]==27 else None
        page=f.page;owner=e._inner.delegate._reward;opt=getattr(owner,'choices',{}).get(a)
        f=step(s,f,a);v=e._raw.raw_base
        if words and not v[7] and v[6]==2:
            record=dict(root_action=j,actor=enemy_receipt(e._source._env,f.engine_steps),words=words,post=assets.rng(e),stats=list(v[:26]),
                   raw=v[322:370],route_sha=io.sha(path),registered_interactions=[])
        elif record:record['registered_interactions'].append(dict(j=j,action=a,prior=page,choice=opt,result=f.page))
    assert record is not None;io.write(HERE/'GENERATION.json',record);print(record['actor'],record['registered_interactions'],flush=True)

if __name__=='__main__':run()
