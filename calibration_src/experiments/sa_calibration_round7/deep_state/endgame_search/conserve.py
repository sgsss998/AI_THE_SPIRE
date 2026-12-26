"""A bounded battle portfolio that spends more effort to preserve health in later rooms."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from importlib import import_module
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .tournament import HERE,build,write
from .compact import build as deck_plan
from .early_keys import choose as seek_key
from ..natural import run as natural
from silent_env.observation import schema
from ...episode import option_row


@lru_cache(None)
def alternative():
    source=(HERE/'battle.cpp').read_text()
    native=(HERE.parent/'natural/search.cpp').read_text()
    header=native[native.index('static std::vector<int> signature('):native.index('PYBIND11_MODULE')]
    source=source.replace('static uint64_t scramble',header+'static uint64_t scramble')
    source=source.replace('py::make_tuple(position(b),raw(a))','py::make_tuple(signature(b),raw(a))')
    source=source.replace('"../natural/beam.hpp"','"'+str(HERE.parent/'natural/beam.hpp')+'"')
    source=source.replace('PYBIND11_MODULE(_r7_endgame_search','PYBIND11_MODULE(_r7_conserve')
    with TemporaryDirectory() as tmp:
        edited=Path(tmp)/'planner.cpp';edited.write_text(source)
        return build(tmp,edited,'_r7_conserve')


class Search:
    def __init__(self):
        self.baseline=natural.search()
        self.natives=0

    def key(self,core):
        return self.baseline.key(core)

    def plan(self,core,budget,defensive,style):
        hp,won,moves=self.baseline.plan(core,budget,defensive,style)
        floor,turn,current_hp=self.key(core)[:3]
        if floor<17 or won and hp>=current_hp:
            return hp,won,moves
        hard=floor in (33,50,51,55,56)
        trials=28 if hard else (7 if not won or current_hp-hp>=4 else 3)
        width=300 if hard else 150
        for variant in range(trials):
            self.natives+=1
            result=alternative().plan(core,width,variant)
            if result['win'] and (not won or result['remaining']>hp):
                hp,won,moves=result['remaining'],True,result['moves']
                if hp>=current_hp:
                    break
        return hp,won,moves


def chooser():
    base=deck_plan('swap_poison')
    skipped=set(); viewed=None
    events={value+1:name for name,value in schema()['enums']['Event'].items()}
    def choose(f,legal):
        nonlocal viewed
        v=f.state.vector
        if v[6]==1 and events.get(v[9])=='THE_MOAI_HEAD' and v[0]<.65*v[1] and 110 in legal:return 110
        if v[6]==1 and events.get(v[9])=='SENSORY_STONE' and 110 in legal:return 110
        if v[6]==10:
            a=base(f,legal)
            if a==177 and viewed is not None:
                skipped.add(viewed)
            return a
        if f.page=='COMBAT_REWARD':
            rows=[(a,option_row(v,a)) for a in legal if 110<=a<166]
            for a,r in rows:
                if not r:continue
                key=(v[3],tuple(r[:4]))
                if r[0]==15:
                    if key in skipped:continue
                    viewed=key
                else:viewed=None
                return a
            if 171 in legal:return 171
        a=seek_key(f,legal)
        if a is not None:return a
        if v[6]==7 and v[0]<v[1] and 110 in legal and option_row(v,110)[:2]==(10,0):return 110
        return base(f,legal)
    return choose


def route(seed,edition,prefix=(),cap=1800,pick=None):
    began=monotonic();ed=import_module(edition) if isinstance(edition,str) else edition
    tactical=Search()
    follow=_local_dependencies(natural.follow,search=lambda:tactical)
    q=follow(seed,-165,0,edition=ed,explicit_actions=list(prefix),cap=cap,opening_record={},defensive=True,
             boss_style=6,flavor=62,commit_choices=True,planned_rooms=pick or chooser())
    q['extra_tactical_trials']=tactical.natives
    q['independent_replay']=natural.replay(q)
    q['policy_wall_seconds']=round(monotonic()-began,2)
    return q


def game(seed,edition,cap=1800):
    return route(seed,edition,cap=cap)
