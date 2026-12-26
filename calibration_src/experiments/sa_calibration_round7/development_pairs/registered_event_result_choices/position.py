"""Record the physical random streams and pool heads from immediately before and after choosing the event."""
from . import source
from ...deep_events.wheel_relics.session import observer,words,Sequence
from ...shop_range.followup.effects import paint
from ...event_results import session as model

def state(e):
    data=observer().audit(e._source._env)
    return dict(relic=words(data['all_rng'][11]),misc=words(data['all_rng'][6]),floor=data['floor'],steps=data['steps'],
                pools={k:tuple(data[k]) for k in ('common','uncommon','rare')})

def run():
    out={}
    for case in source.cases():
        i=case['index'];e,s,f=source.c.replay(source.parent,case['job'],case['prefix'][:-1]);pre=state(e);v=f.state.vector
        f=source.c.step(s,f,case['prefix'][-1]);post=state(e);after=source.files.read(source.HERE/f'CASE_{i}.json')['after'];name,count=after['relics'][-1]
        stream=Sequence(pre['relic']);roll=stream.integer(100);tier='common' if roll<50 else 'uncommon' if roll<83 else 'rare'
        print(i,name,model.relic_id(name),roll,tier,pre['pools'][tier][:3],stream.state()==post['relic'],pre['misc'],post['misc'],flush=True)
        out[i]=dict(pre=pre,post=post,source_seed=case['job']['seed'],roll=roll,tier=tier,after=name)
    source.files.write(source.HERE/'POSITIONS.json',out)
if __name__=='__main__':run()
