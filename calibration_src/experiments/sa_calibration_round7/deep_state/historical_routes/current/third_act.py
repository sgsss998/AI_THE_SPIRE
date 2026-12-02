"""Use the revealed third-act map to minimize forced elites and collect the remaining key before the bosses."""
from argparse import ArgumentParser
from functools import lru_cache
from .history_chests import RUNS,HERE,read,write,chooser,route
from ...endgame_search.late_policy import build
from ....episode import ROOM,option_row
from .dark_room import candidate as parent
from .shape_offers import session as drops
from ....bonfire_offerings import Session as Projected
from ....opening_inventory import version
from dataclasses import replace

TAG='+historical-deep-choice-union-v1'
make_engine=parent.make_engine
checks=parent.checks
class Projection(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Projection(drops.attach(parent.make_session(e)),e)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/third_act.py','deep_state/historical_routes/current/shape_offers/session.py'))
def choose(human,flavor):
    default,evidence=chooser(human);maps=[]
    def pick(f,legal):
        a=default(f,legal);v=f.state.vector
        if v[4]!=3:return a
        if v[6]==7 and not v[12]:
            return next((a for a in legal if 110<=a<170 and option_row(v,a)[:2]==(10,2)),a)
        if v[6]!=5:return a
        layer=int(v[11])+1;targets=[(a,int(option_row(v,a)[1])) for a in legal if 110<=a<117 and option_row(v,a)[:1]==(7,)]
        if not targets:return a
        weights={'ELITE':-40,'MONSTER':-5,'EVENT':6,'TREASURE':5,'REST':11,'SHOP':3}
        if flavor=='quiet':weights.update(EVENT=3,MONSTER=-2,REST=10)
        @lru_cache(None)
        def score(col,y):
            p=112+2*(7*y+col);kind=ROOM.get(int(v[p]));edges=int(v[p+1])
            st=weights.get(kind,0);nodes=[col+t-1 for t in range(3) if edges&(1<<t) and 0<=col+t-1<7] if y<14 else []
            return st+max((score(c,y+1) for c in nodes),default=0.)
        ranks=[(score(col,layer),j,col) for j,col in targets]
        best=max(ranks,key=lambda z:(z[0],-z[1] if flavor=='quiet' else z[1]))
        maps.append(dict(floor=v[3],choices=ranks,chosen=best));return best[1]
    return pick,evidence,maps

def main(source,step,starting,flavor,name):
    from importlib import import_module
    ed=import_module(__spec__.name)
    data=read(HERE/source);native,=RUNS.glob('*THE_SILENT/1718091506.run');pick,history,maps=choose(read(native),flavor)
    prefix=data['actions'][:step]+([starting] if starting else [])
    result=route(data['seed'],ed,prefix=prefix,pick=pick,cap=2400)
    result.update(source_prefix=source,prefix_step=step,directed_opening=starting,route_rule=flavor,map_scores=maps,matched=history)
    write(HERE/name,result);print(name,result['peak'],len(result['actions']),result['reason'],result['end'],flush=True)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('source');p.add_argument('step',type=int);p.add_argument('starting',type=int)
    p.add_argument('flavor');p.add_argument('name');a=p.parse_args();main(a.source,a.step,a.starting,a.flavor,a.name)
