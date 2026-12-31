from functools import lru_cache,partial
from pathlib import Path
from tempfile import TemporaryDirectory
from . import stages,arena
from ...deep_state.historical_routes.current.build_paths import segments
from ...deep_state.historical_routes.current.build_paths.late_branches import search
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .collector_purse import edition
import sys
@lru_cache
def compiler():
    root=segments.P
    cpp=(segments.sim.HERE/'battle.cpp').read_text().replace('../natural/beam.hpp',str(segments.sim.HERE.parent/'natural/beam.hpp'))
    start=cpp.index('static double quality(');stop=cpp.index('static std::vector<int> raw',start)
    tail=(root/'segments.cpp.inc').read_text().replace('PYBIND11_MODULE(_r7_awakened_segments','PYBIND11_MODULE(_r7_conserved_catalysts')
    tail=tail.replace('return r;', '''int remaining=0,held=0,wraith=0;
    auto read=[&](const CardInstance& c, bool hand){
        if(c.id==CardId::CATALYST){remaining+=c.upgraded?2:1;held+=hand;}
        if(c.id==CardId::WRAITH_FORM)wraith+=c.upgraded?3:2;
    };
    for(int j=0;j<b.cards.cardsInHand;j++)read(b.cards.hand[j],true);
    for(const auto& c:b.cards.drawPile)read(c,false);
    for(const auto& c:b.cards.discardPile)read(c,false);
    r["left_cat"]=remaining;r["held_cat"]=held;r["left_wraith"]=wraith;return r;''',1)
    code=cpp[:start]+(arena.HERE/'phase_score.inc').read_text()+cpp[stop:cpp.index('static py::dict choose',stop)]+tail
    with TemporaryDirectory() as temp:
        source=Path(temp)/'search.cpp';source.write_text(code);return segments.sim.build(temp,source,'_r7_conserved_catalysts')
def metrics(x):
    phase2=x['phase']==2;remaining=x['boss']+(0 if phase2 else 320)
    life=x['life']+x['ghost']*15;poison=x['poison'];cats=x['left_cat'];w=x['left_wraith'];cults=x['cults'];rate=x['fumes']
    return (life+poison*3-remaining*.6-cults*.58,life+rate*3+(0 if phase2 else 27)*cats+6*w-remaining*.2-cults,
            -remaining+poison*5-cults*.22,life+cats*16+w*8+poison*3-remaining*.25-cults*.8,
            (320 if phase2 else 0)+life*2+w*6+cats*11+poison*6-remaining*.2,
            (180 if phase2 else 0)+life+14*x['held_cat']+poison*4+rate*12-remaining*.34-cults*.2)
def run(src,label,cut,width,keep,styles,salt,*first):
    plan=partial(bind(search.plan,metrics=metrics),victory_budget=4)
    return bind(search.run,HERE_OUT=arena.HERE,candidate=edition,compiler=compiler,plan=plan)(src,label,cut,first,width,keep,styles,salt)
if __name__=='__main__':run(*sys.argv[1:3],*map(int,sys.argv[3:]))
