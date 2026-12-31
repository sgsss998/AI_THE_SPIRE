from pathlib import Path
from experiments.sa_calibration_round3.fresh.replay import model
from ..gremlin_leader.verify import at,step
from ..natural.run import read,write,replay,follow,HERE as NATURAL
from . import live_orbs as ed
from . import stasis
HERE=Path(__file__).resolve().parent


def run():
    q=read(NATURAL/'boss_search/7-192.json');seed=q['seed'];line=q['actions']
    _,_,old=at(ed.base,seed,line);assert not any(old.supported_actions)
    e,s,f=at(ed,seed,line[:-1]);original=stasis.captured(e,f);before=model(f,e);f=step(s,f,line[-1]);after=model(f,e)
    assert original[0]==114 and original[8]==18 and after['hand'][-1]==['Discovery',0]
    assert stasis.captured(e,f)[:8]==(0,)*8 and stasis.captured(e,f)[8:]==original[8:]
    assert before['enemies'][0][1]==12 and after['enemies'][0][1]==0 and after['supported']==[170]
    g=step(s,f,170);later=model(g,e);assert not any(10<=a<20 for a in later['supported'])
    route=follow(seed,-192,0,flavor=34,edition=ed,explicit_actions=line,commit_choices=True,defensive=True,boss_style=7)
    route['independent_replay']=replay(route);write(HERE/'after-orb.json',route)
    write(HERE/'ORB_DEATH.json',dict(seed=seed,normal_inputs=len(line),last_action=line[-1],cards_before=original,
       orphaned_old_actions=0,new_actions=after['supported'],returned=after['hand'][-1],surviving_offers=later['supported'],
       natural_peak=route['peak'],natural_end=route['end'],natural_inputs=len(route['actions']),replay=True))
    print(route['peak'],route['reason'],len(route['actions']),flush=True)
if __name__=='__main__':run()
