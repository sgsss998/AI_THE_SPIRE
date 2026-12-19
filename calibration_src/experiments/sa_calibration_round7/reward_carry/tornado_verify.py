from . import tornado_candidate,verify,tornado
from ..elite_claims.survey import records
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..treasure_claims.verify import options
from experiments.sa_calibration_round6.reference import write

def run():
    group,r=next(x for x in records() if x[1]['seed']==5186900250428908628)
    def fresh():return to(tornado_candidate,r['seed'],r['actions'])
    e,s,f=fresh();print(f.page,legal(f),f.action_gaps,flush=True);open=options(f)
    assert f.page=='COMBAT_REWARD' and not f.action_gaps and {2,5}<=set(open)
    f=step(s,f,open[2]);print(f.page,legal(f),f.action_gaps,flush=True);assert f.page==tornado.PAGE
    options_by_slot=[a for a in legal(f) if 110<=a<170];routes=[[171],[open[5],171]]+[[open[2],a,171] for a in options_by_slot]
    if 105 in legal(f):routes.append([open[2],105,options_by_slot[0],171])
    out=[]
    for route in routes:
        e,s,f=fresh();trace=[]
        for a in route:
            old=f;v=f.state.vector
            f=step(s,f,a);w=f.state.vector
            assert old.policy_mask==old.supported_actions and not old.action_gaps
            if old.page==tornado.PAGE and 110<=a<170:
                assert w[3114:3118]==(2,0,0,int(v[2684+a-110])-202)
                assert not {2,5}.intersection(options(f))
            if a==open[5] and old.page=='COMBAT_REWARD':assert w[14]==1 and not {2,5}.intersection(options(f))
            trace.append(dict(action=a,page=old.page,next_page=f.page,offered=legal(old),belt=v[17:22],target=w[3114:3118],keys=w[12:15],gold=w[2],complete=old.policy_mask is not None and not old.action_gaps))
        assert f.state.vector[6]==5;out.append(trace)
    return dict(seed=r['seed'],steps=len(r['actions']),routes=out)
if __name__=='__main__':write(verify.HERE/'TORNADO.json',run())
