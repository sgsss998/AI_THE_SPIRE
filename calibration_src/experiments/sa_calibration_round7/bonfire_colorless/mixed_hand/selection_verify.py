from concurrent.futures import ProcessPoolExecutor
from experiments.hand_binding_v3.hand_binding import Layout
from experiments.sa_calibration_round6.reference import write
from ... import timed_inventory as parent
from ...grids.verify import step
from ...bonfire_offerings import Session
from ..verify import keys
from . import examples,selection
class WithRows(Session):
    def project(self,f):return selection.project(f,self.engine)
class Edition:
    make_engine=staticmethod(parent.make_engine)
    @staticmethod
    def make_session(e):return WithRows(parent.make_session(e),e)
def branch(job):
    name,prefix,a=job;seed,idx=examples.JOBS[name]
    e,s,f=examples.at(seed,idx,Edition)
    for x in prefix:f=step(s,f,x)
    raw=e._raw; l=Layout(raw.hand_order.remaining,raw.hand_order.selected); cap=raw.choice_metadata['selection']['pick_count']
    legal=keys(f);expected={179+j for j in range(len(l.selected))}
    if len(l.selected)<cap:expected.update(110+j for j in range(len(l.remaining)))
    if name!='discard' or cap==len(l.selected):expected.add(172)
    assert expected==set(legal) and not f.action_gaps and f.policy_mask==f.supported_actions,(name,prefix,legal,expected,f.action_gaps)
    assert a in legal
    after=step(s,f,a);rr=e._raw
    if a==172:assert not rr.hand_order.active or rr.choice_metadata['selection']['task_name']!=raw.choice_metadata['selection']['task_name']
    else:
        x=l.advance(a);assert (rr.hand_order.remaining,rr.hand_order.selected)==(x.remaining,x.selected)
        assert after.state.vector[0:3]==f.state.vector[0:3]
    return dict(seed=seed,task=name,step=idx,extra=prefix,action=a,rows=legal,physical_before=[l.remaining,l.selected],
                physical_after=[rr.hand_order.remaining,rr.hand_order.selected],post=after.page,cap=cap)
def run():
    jobs=[]
    for name,b,buttons in [('purity',[],[172,179]),('discard',[],[110,111,112,179]),('discard',[110,110],[172,179,180,181]),('gamble',[],[110,111,112,172,179]),('gamble',[110,110,110],[172,179,180,181,182])]:
        jobs.extend((name,b,a) for a in buttons)
    with ProcessPoolExecutor(2) as pool:data=list(pool.map(branch,jobs))
    write(examples.HERE/'SELECTION_RESULT.json',data)
if __name__=='__main__':run()
