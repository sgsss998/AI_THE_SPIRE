"""Probe each last legal position and ensure excess input fails visibly."""
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from experiments.sa_calibration_round7.deep.entry import prepared
from ....first import write
from ......endgame_search.tournament import step
from . import edition

def run():
    source=edition.observer();rejections=[]
    limits=[10,64,64,64,4]
    source.check_counts(*limits)
    for j in range(5):
        bad=list(limits);bad[j]+=1
        try:source.check_counts(*bad)
        except OverflowError as err:rejections.append(str(err))
        else:raise AssertionError('An over-capacity location was silently accepted')
    runtime=SimpleNamespace(make_engine=lambda:edition.card_parent.make_engine(original_sources=()),make_session=edition.card_parent.make_session)
    with TemporaryDirectory() as tmp:
        init=build(tmp,edition.HERE/'entry.cpp','_r7_mixed_dagger_entry')
        trial=build(tmp,edition.HERE/'extent.cpp','_r7_instance_extent')
        e,s,f=prepared(runtime,35,lambda env:init.prepare(env,40));f=step(s,f,110);env=e._source._env
        trial.fill(env,4)
        values=edition.project(e,f).state.vector[3446:]
        assert list(values)==[*range(100,110),*range(200,264),*range(300,364),*range(400,464),*range(500,504)]
        trial.draw_order(env,0);normal=tuple(source.read(env,f.engine_steps))[10:13]
        assert normal==(26,40,400)
        trial.fill(env,4);trial.draw_order(env,1)
        direct=tuple(source.read(env,f.engine_steps))[10:13];assert direct==(40,26,400)
        trial.fill(env,5)
        try:edition.project(e,f)
        except OverflowError as err:live_error=str(err)
        else:raise AssertionError('Fifth actual pending copy passed the 3652 projection')
    write(edition.HERE/'LIMITS.json',dict(width=3652,old_prefix=3446,limits=limits,
            first_to_last_positions=206,last_values=[109,263,363,463,503],
            stable_grouped_draw=normal,raw_order_draw=direct,rejections=rejections,
            actual_fifth_queued_template=live_error))
    print('All 206 positions and five reported overflows checked',flush=True)

if __name__=='__main__':run()
