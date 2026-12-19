"""A killing poison tick at end turn must release the correct one of two same-name cards."""
from pathlib import Path
from experiments.sa_calibration_round3.fresh.replay import model
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ..bronze_boss import retail_stasis
from ..bronze_boss.orb_death import returned
from . import candidate
HERE=Path(__file__).resolve().parent

def run():
    trial=read(SEARCH/'win-7311000000000000003-0.json');source=read(SEARCH/'route-7311000000000000003.json')
    seed=source['seed'];line=trial['actions'];assert line[-1]==170
    oe,os,old=at(candidate.prior,seed,line);assert not any(old.supported_actions)
    e,s,f=at(candidate,seed,line[:-1]);first=f.state.vector[-16:-8];second=f.state.vector[-8:]
    assert first[0]==second[0] and first[7]!=second[7] and f.state.vector[1098]==11
    nextf=step(s,f,170);m=model(nextf,e)
    assert m['enemies'][2][1]==0 and m['supported'] and nextf.state.vector[-16:-8]==first
    assert not any(nextf.state.vector[-8:])
    assert returned().hand(e._source._env,nextf.engine_steps,second[0],second[1],second[7])
    assert not returned().hand(e._source._env,nextf.engine_steps,first[0],first[1],first[7])
    assert all(not 30<=a<40 for a in m['supported'])
    retail_stasis.run()
    write(HERE/'RESULT.json',dict(seed=seed,prefix=len(line),last_public_action=170,old_supported=[],
          left_captured=first,right_returned=second,right_before_hp=11,after=m['enemies'],new_supported=m['supported'],
          physical_hand_uid=second[7],other_uid_absent_from_hand=first[7],
          retail_original=read(HERE.parent/'bronze_boss/RETAIL_STASIS.json')))
    print('Two Bullet Times: only the dead orb’s card returns after the poison tick',flush=True)
if __name__=='__main__':run()
