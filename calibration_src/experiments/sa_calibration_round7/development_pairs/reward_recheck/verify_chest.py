"""Execute every visible button on previously partial chest and elite reward pages."""
from types import SimpleNamespace
from ... import process_event_and_retain as base
from ...bonfire_offerings import Session as Projection
from ...wall.verify import step, legal
from . import chest_gold, survey


class Public(Projection):
    def project(self,f):
        return chest_gold.project(f,self.engine)


def make_engine(**kwargs):
    return chest_gold.install(base.make_engine(**kwargs))


def make_session(engine):
    return Public(base.make_session(engine),engine)


module=SimpleNamespace(make_engine=make_engine,make_session=make_session)


def at(case):
    e,s,f=survey.session(case['process'],case['seed'],module)
    for a in case['actions']:
        f=step(s,f,a)
    return e,s,f


def compare(case):
    engine, _, f=at(case)
    owner=engine._inner.delegate._reward
    print(case['seed'],case['index'],type(owner).__name__,legal(f),f.action_gaps,owner.frame().policy.unknown_actions,flush=True)
    assert f.policy_mask==f.supported_actions and not f.action_gaps and set(legal(f))==survey.permissions(f)
    bets=[]
    for action in legal(f):
        e,s,g=at(case);rw=e._inner.delegate._reward
        kind,physical=rw._actions[action]
        before=e._raw.raw_base;kernel=e._source._env.clone()
        if physical is not None:
            assert kernel.is_valid(physical) and kernel.step(physical)
        n=step(s,g,action)
        assert tuple(kernel.observe())==e._raw.raw_base, (action,kind)
        if kind=='gold':
            amount=before[323+6*(physical-81)]
            expected=0 if chest_gold.ECTO in dict(chest_gold.chests.game.relics(before)) else amount
            assert n.state.vector[2]==before[2]+expected
        if kind=='relic' and before[323+6*(physical-81)]==chest_gold.BELT:
            assert n.state.vector[16]==before[16]+2 and n.state.vector[17:22]==before[17:22]
            assert n.state.vector[14]==before[14] and 5 not in n.state.vector[322:706:6]
        bets.append(dict(action=action,kind=kind,physical=physical,after=n.page,gold=n.state.vector[2],controls=legal(n)))
    return dict(seed=case['seed'],index=case['index'],page=f.page,branches=bets)


if __name__=='__main__':
    cases=[r for r in survey.campaign.read(survey.HERE/'ROUTES.json')
           if r['observed']['holders'] and r['observed']['holders'][0].split('.')[-1] in ('EliteLoot','Chest')]
    cases.extend(r for r in survey.campaign.read(survey.HERE/'MIXED_REWARDS.json') if r['seed']==8011059893217155464)
    records=[compare(r) for r in cases]
    survey.campaign.write(survey.HERE/'CHEST_ELITE.json',records)
