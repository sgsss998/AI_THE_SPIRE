"""Spend the tactical search on the free Panache engine and the physical Nightmare targets it can copy."""
from argparse import ArgumentParser
from tempfile import TemporaryDirectory
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import segments
from . import search

def compiler():
    root=segments.P
    cpp=(segments.sim.HERE/'battle.cpp').read_text().replace('../natural/beam.hpp',str(segments.sim.HERE.parent/'natural/beam.hpp'))
    start=cpp.index('static double quality(');stop=cpp.index('static std::vector<int> raw',start)
    profile=(root/'poison_combo.cpp.inc').read_text()
    extra=(root/'dream_bonus.cpp.inc').read_text()+'''
    int flow=0,free=0,thorns=p.getStatus<PlayerStatus::THORNS>();
    int panache=p.getStatus<PlayerStatus::PANACHE>();
    for(int j=0;j<b.cards.cardsInHand;++j){
        const auto &c=b.cards.hand[j];
        flow+=c.id==CardId::CALCULATED_GAMBLE || c.id==CardId::ACROBATICS || c.id==CardId::BACKFLIP;
        free+=c.costForTurn==0;
        if(c.id==CardId::PANACHE && nightmare && !panache)
            cooperation+=pref(v,23,0.,45.);
    }
    for(const auto &pair:b.nightmares){
        if(pair.first.id==CardId::PANACHE)
            cooperation+=pair.second*pref(v,21,7.,33.);
        if(pair.first.id==CardId::NOXIOUS_FUMES || pair.first.id==CardId::CALTROPS)
            cooperation+=pair.second*pref(v,22,1.,10.);
    }
    cooperation+=panache*pref(v,19,1.5,8.)+thorns*pref(v,20,2.,9.);
    cooperation+=std::min(3,free)*panache*.18+std::min(2,flow)*panache*.4;
    if(panache>0)
        cooperation+=std::max(0,5-p.panacheCounter)*panache*.20;
    '''
    profile=profile.replace('double life=',extra+'\n    double life=').replace('+engine+combos','+engine+combos+cooperation')
    code=cpp[:start]+profile+cpp[stop:cpp.index('static py::dict choose',stop)]+(root/'segments.cpp.inc').read_text()
    with TemporaryDirectory() as temp:
        file=Path(temp)/'scorer.cpp';file.write_text(code)
        return segments.sim.build(temp,file,'_r7_awakened_segments')

def scoring(x):
    axes=segments.metrics(x)
    rate=x['panache'];remaining=x['boss']+(320 if x['phase']==1 else 0)
    return (axes[0]+rate*2,axes[1],axes[2]+rate*12,axes[3]+rate*6,
            x['life']+24*x['ghost']+rate*9+x['poison']*4-.1*remaining,axes[5]+rate*3)

if __name__=='__main__':
    arg=ArgumentParser()
    arg.add_argument('source');arg.add_argument('name');arg.add_argument('--cut',type=int)
    arg.add_argument('--width',type=int,default=220);arg.add_argument('--keep',type=int,default=28)
    arg.add_argument('--styles',type=int,default=4);arg.add_argument('--salt',type=int,default=46)
    q=arg.parse_args()
    plan=_local_dependencies(search.plan,metrics=scoring)
    _local_dependencies(search.run,compiler=compiler,plan=plan)(q.source,q.name,q.cut,[],q.width,q.keep,q.styles,q.salt)
