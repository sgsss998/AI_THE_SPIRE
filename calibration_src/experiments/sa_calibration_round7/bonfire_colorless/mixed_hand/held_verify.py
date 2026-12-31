from ..verify import keys
from ...bonfire_offerings import Session
from ... import timed_inventory as old
from ...grids.verify import step
from . import held,examples
from experiments.sa_calibration_round6.reference import write
from concurrent.futures import ProcessPoolExecutor
class WithQueue(held.Public,Session):
    def project(self,f):return self.remember(held.project(f,self.engine))
class Edition:
    @staticmethod
    def make_engine():return held.install(old.make_engine())
    @staticmethod
    def make_session(e):return WithQueue(old.make_session(e),e)
def branch(job):
    seed,n=job;e,s,f=examples.at(seed,n,Edition);before=f;raw=e._raw
    assert 70 in keys(f) and 105 in keys(f) and not f.action_gaps,(f.action_gaps,keys(f),e._current.action_gaps)
    f=step(s,f,70);wire=int(before.state.vector[17])
    assert f.state.vector[3173:3223].count(wire*6)==1 and e._raw.hand_order==raw.hand_order and not f.state.vector[17]
    transitions=[];original_task=e._raw.choice_metadata['selection']['task_name']
    for _ in range(14):
        if not e._raw.hand_order.active:break
        task=e._raw.choice_metadata['selection']['task_name'];a=172 if f.supported_actions[172] else 110
        f=step(s,f,a);transitions.append((task,a,e._raw.choice_metadata['selection']['task_name']))
    assert not any(f.state.vector[3173:3223]) and not e._raw.hand_order.active
    name=held.POT[wire];assert name!='GAMBLERS_BREW' or any(t=='GAMBLE' for t,_,_ in transitions)
    return dict(seed=seed,step=n,source=original_task,name=name,slot=0,order_before=[raw.hand_order.remaining,raw.hand_order.selected],continuation=transitions,
                powers_before=before.state.vector[905:993],powers_after=f.state.vector[905:993],end_page=f.page)
def run():
    with ProcessPoolExecutor(2) as pool:data=list(pool.map(branch,[(410299186149104573,100),(3464823107139741588,46),(3254858126322200499,189),(2460366333075230309,250)]))
    write(examples.HERE/'HELD_RESULT.json',data)
if __name__=='__main__':run()
