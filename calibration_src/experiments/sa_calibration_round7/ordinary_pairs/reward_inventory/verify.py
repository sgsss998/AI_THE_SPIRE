"""Exercise every displayed physical claim, exit, drink and discard independently at the 12 old decisions."""
from ...shop_range.audit import POT
from ...shop_range.followup import effects
from ...event_results.session import deck
from . import context as c, session
from .map_return import candidate


def offers(v):
    return [list(v[i:i+5]) for i in range(322,706,6) if v[i] and not v[i+4]]


def branch(route, action, edition):
    engine,owner,before=c.at(route,edition)
    v=before.state.vector
    oracle=session.bottles.OUTSIDE
    rows=offers(v);back=177 if before.page=='CARD_REWARD' else 171
    expected={110+i for i in range(len(rows))}|{back}
    for j,wire in enumerate(v[17:17+int(v[16])]):
        if wire:expected.add(105+j)
        if wire in oracle:expected.add(70+j)
    assert set(c.legal(before))==expected and before.policy_mask==before.supported_actions and not before.action_gaps
    env=engine._source._env
    prior=effects.reader().streams(env)[0]
    after=c.step(owner,before,action);w=after.state.vector
    later=effects.reader().streams(env)[0]
    assert not edition.checks.audit_frame(before) and not edition.checks.audit_frame(after)
    assert not edition.checks.audit_transition(before,action,after)
    if action<110:
        slot=action-70 if action<75 else action-105
        assert offers(v)==offers(w) and before.page==after.page and deck(v)==deck(w)
        if action>=105:
            want=list(v[17:22]);want[slot]=0;assert w[17:22]==tuple(want) and v[:3]==w[:3] and prior==later
        elif v[17+slot]==effects.BREW:
            want,hp,rng=effects.expected_brew(v,slot,prior)
            assert w[17:22]==want and w[:3]==(hp,v[1],v[2]) and later==rng
        else:
            assert v[17+slot]==session.bottles.FRUIT and session.bottles.drank(v,w,slot) and prior==later
    elif action==back:
        want='COMBAT_REWARD' if before.page=='CARD_REWARD' else 'DELEGATED'
        assert after.page==want and v[:3]==w[:3] and v[17:22]==w[17:22]
        if route['seed']==4000025:
            assert w[-6]==1 and 176 in c.legal(after)
            reopened=c.step(owner,after,176)
            assert reopened.page=='COMBAT_REWARD' and reopened.state.vector[:3]==v[:3] and reopened.state.vector[17:22]==v[17:22] and offers(reopened.state.vector)==rows
    else:
        chosen=rows[action-110];kind,wire=chosen[:2]
        if kind==4:assert w[2]-v[2]==wire
        elif kind==15:assert after.page=='CARD_REWARD'
        elif kind==1:assert deck(w)==deck(v)+((wire,chosen[2]),)
        elif kind==3:
            if 0 not in v[17:17+int(v[16])]:assert rows==offers(w) and v[17:22]==w[17:22]
            else:assert w[17+v[17:17+int(v[16])].index(0)]==wire
        else:raise ValueError(chosen)
    return dict(action=action,before=before.page,after=after.page,offered=rows,remaining=offers(w),hp_gold_before=v[:3],hp_gold_after=w[:3],
                belt_before=v[17:22],belt_after=w[17:22],initial_rng=prior,final_rng=later,rights_after=c.legal(after))


def run():
    ed=candidate.wrap(c.base);result=[]
    baseline=c.campaign.read(c.HERE/'BASELINE.json')
    for route in c.routes():
        witness=next(r for r in baseline if (r['index'],r['seed'])==(route['index'],route['seed']))
        e,s,f=c.at(route,ed)
        rows=[branch(route,a,ed) for a in c.legal(f)]
        result.append(dict(seed=route['seed'],index=route['index'],page=f.page,old=witness['public']['legal'],
                           now=c.legal(f),all_branches=rows))
        print(route['seed'],route['index'],len(rows),'passed',flush=True)
    c.campaign.write(c.HERE/'BRANCHES.json',dict(decisions=len(result),count=sum(len(r['all_branches']) for r in result),cases=result))
if __name__=='__main__':run()
