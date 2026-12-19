"""Search the actually reached Donu and Deca from the same public three-key route."""
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import lru_cache
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import segments
from . import search
from .port import HERE_OUT

def compiler():
    src=(segments.sim.HERE/'battle.cpp').read_text().replace('../natural/beam.hpp',str(segments.sim.HERE.parent/'natural/beam.hpp'))
    a=src.index('static double quality(');b=src.index('static std::vector<int> raw',a)
    q=(segments.sim.HERE/'donu_score.hpp').read_text().replace('return health+setup-enemies', '''
    int fairy=0;for(auto potion:b.potions)fairy+=potion==Potion::FAIRY_POTION;
    double carry=p.getStatus<PlayerStatus::PANACHE>()*pref(variant,8,1.,7.)
        +p.retainCardsAmount*pref(variant,9,5.,27.)+p.getStatus<PlayerStatus::THORNS>()*pref(variant,10,2.,8.);
    for(const auto &n:b.nightmares)if(n.first.id==CardId::WRAITH_FORM || n.first.id==CardId::CATALYST)
        carry+=pref(variant,11,7.,22.)*n.second;
    double effective=p.curHp+fairy*(p.maxHp*.3);
    if(exposure>=effective && effective>0)carry-=pref(variant,12,25.,110.);
    return health+setup+carry-enemies''')
    stage=(segments.P/'segments.cpp.inc').read_text()
    stage=stage.replace('b.monsters.arr[2].miscInfo','b.monsters.arr[0].miscInfo')
    stage=stage.replace('const auto &m=b.monsters.arr[2]','const auto &m=b.monsters.arr[1]')
    stage=stage.replace('r["phase"]=m.miscInfo?2:1;r["boss"]=m.curHp','r["phase"]=3-intact;r["boss"]=cult')
    stage=stage.replace('r["cults"]=cult','r["cults"]=b.monsters.arr[0].curHp')
    stage=stage.replace('r["poison"]=m.poison','r["poison"]=m.poison+b.monsters.arr[0].poison')
    stage=stage.replace('(after->monsters.arr[2].miscInfo?0:320)+after->monsters.arr[2].curHp','after->monsters.arr[0].curHp+after->monsters.arr[1].curHp')
    stage=stage.replace('b.monsters.arr[2].curHp','b.monsters.arr[0].block').replace('b.monsters.arr[2].poison','b.monsters.arr[0].poison+b.monsters.arr[1].poison')
    source=src[:a]+q+src[b:src.index('static py::dict choose',b)]+stage
    with TemporaryDirectory() as tmp:
        code=Path(tmp)/'twins.cpp';code.write_text(source)
        return segments.sim.build(tmp,code,'_r7_awakened_segments')

def metrics(x):
    both=x['boss'];deca=x['cults'];donu=both-deca
    life=x['life']+27*x['fairy'];spell=x['ghost'];growth=x['poison']*3+x['panache']+2*x['fumes']
    return (life-.24*both+growth, -donu+growth+x['phase']*130, -deca+spell*11,
            spell*18+life+growth*2+.6*x['dex']-.12*both,
            -both-.5*min(deca,donu)+spell*8,life+growth+7*x['retain']-.3*min(deca,donu))

def run():
    from argparse import ArgumentParser
    parser=ArgumentParser();parser.add_argument('source');parser.add_argument('name')
    parser.add_argument('--width',type=int,default=320);parser.add_argument('--keep',type=int,default=40)
    parser.add_argument('--styles',type=int,default=5);parser.add_argument('--salt',type=int,default=5)
    args=parser.parse_args()
    play=_local_dependencies(search.run,compiler=lru_cache(maxsize=1)(compiler),
                             plan=_local_dependencies(search.plan,metrics=metrics))
    play(args.source,args.name,None,[],args.width,args.keep,args.styles,args.salt)

if __name__=='__main__':run()
