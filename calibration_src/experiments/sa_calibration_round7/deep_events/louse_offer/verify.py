from collections import Counter
from pathlib import Path
from random import Random
from ...episode import select
from ...selection_inventory.card_potions.session import extension
from ...selection_inventory.card_potions.retail import generate
from ..distilled import sample
from . import candidate
HERE=Path(__file__).resolve().parent
INPUT=sample.HERE.parents[1]/'development_pairs/remaining-v67/1479678377610447606.json'
def prepare():
    source=sample.read(INPUT);e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(source['seed']);rng0=None;env=e._source._env
    for i,a in enumerate(source['actions']):
        if i==170:rng0=extension().rng(env)
        f=sample.step(s,f,a)
    return source,e,s,f,rng0
def run(a):
    source,e,s,f,rng0=prepare();env=e._source._env
    assert f.policy_mask==f.supported_actions and sample.keys(f)==[110,111,112,177]
    faces=[e._source._backend.CARD_IDS[int(f.state.vector[323+i*6])-1] for i in range(3)];initial=extension().rng(env)
    assert not any(float(x) for x in f.state.vector[1055:1097]) and f.state.vector[1098]==1
    prior=sample.compact(e,f);f=sample.step(s,f,a);post=sample.compact(e,f);rng=extension().rng(env)
    expected=['Defend_G']+([] if a==177 else [faces[a-110]])
    assert post['hand']==expected and not f.action_gaps and post['enemies']==prior['enemies']
    if a!=177:assert extension().cards(env)[0][-1][-1]==0
    visits=Counter();random=Random(source['seed']);future=[dict(aid=a,prior=prior)]
    for n in range(1000):
        if f.done or not any(f.supported_actions):break
        move=select(f,sample.keys(f),random,'survival',visits);future.append(dict(aid=move,prior=sample.compact(e,f)));f=sample.step(s,f,move)
    return dict(aid=a,seed=source['seed'],rng_before=rng0,faces=faces,simulator_rng_at_offer=initial,after_rng=rng,hand=expected,terminal=f.done,floor=int(f.state.vector[3]),reason=f.action_gaps,future=future)
if __name__=='__main__':
    cases=[run(a) for a in (110,111,112,177)]
    compare=generate([dict(kind='POWER',rng_before=cases[0]['rng_before'])])[0]
    packed=[]
    for c in cases:
        assert c['faces']==compare[0] and list(c['simulator_rng_at_offer'])==compare[1]
        assert list(c['after_rng'])==compare[2]['sixty'][1]
        full=sample.read(sample.HERE/'LOUSE_INPUTS.json')['prior']+c.pop('future')
        c['total_inputs']=len(full)
        if c['aid']==177:sample.write(HERE/'PLAN_SKIP.json',dict(inputs=full,endpoint=dict(floor=c['floor'])))
        packed.append(c)
    sample.write(HERE/'RESULT.json',dict(branches=packed,original_java=compare));print([(z['aid'],z['terminal'],z['floor'],z['total_inputs']) for z in packed])
