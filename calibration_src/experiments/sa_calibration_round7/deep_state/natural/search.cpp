#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include "sim/search/BattleScumSearcher2.h"
#include <stdexcept>
#include "beam.hpp"
using namespace sts;
namespace py = pybind11;
using search::ActionType;
static std::vector<int> signature(const BattleContext &b){
    std::vector<int> v{b.floorNum,b.turn,b.player.curHp,b.player.block,b.player.energy,static_cast<int>(b.inputState),b.cards.cardsInHand};
    for(int j=0;j<b.cards.cardsInHand;j++){auto &c=b.cards.hand[j];v.push_back(c.uniqueId);v.push_back(static_cast<int>(c.id));}
    for(int i=0;i<b.monsters.monsterCount;i++){v.push_back(b.monsters.arr[i].curHp);v.push_back(b.monsters.arr[i].block);}
    return v;
}
PYBIND11_MODULE(_r7_natural_search,m) {
    m.def("key",[](const env::Env &env){return signature(env.bc);});
    m.def("plan",[](const env::Env &env,int budget,bool defensive,int bossStyle){
        if(!env.inBattle||env.done()||budget==0||budget>100000||budget < -512)throw std::invalid_argument("expected live combat");
        search::BattleScumSearcher2 searcher(env.bc);
        std::vector<search::Action> chosen;
        if(budget<0)chosen=beam(env.bc,-budget,defensive,bossStyle);
        else{searcher.search(budget);chosen=searcher.bestActionSequence;}
        BattleContext copy=env.bc;
        py::list line;
        for(auto a:chosen){
            if(copy.outcome!=Outcome::UNDECIDED)break;
            std::vector<int> steps;
            switch(a.getActionType()){
                case ActionType::CARD:steps.push_back(a.getSourceIdx()*5+a.getTargetIdx());break;
                case ActionType::POTION:
                    if(a.getTargetIdx()<0)steps.push_back(75+a.getSourceIdx());
                    else steps.push_back(50+5*a.getSourceIdx()+a.getTargetIdx());break;
                case ActionType::END_TURN:steps.push_back(80);break;
                case ActionType::SINGLE_CARD_SELECT:steps.push_back(81+a.getSelectIdx());break;
                case ActionType::MULTI_CARD_SELECT:
                    for(int ix:a.getSelectedIdxs())steps.push_back(81+ix);
                    steps.push_back(env::ACT_CONFIRM);break;
            }
            line.append(py::make_tuple(signature(copy),steps));
            a.execute(copy);
        }
        return py::make_tuple(copy.player.curHp,copy.outcome==Outcome::PLAYER_VICTORY,line);
    },py::arg("env"),py::arg("budget"),py::arg("defensive")=false,py::arg("boss_style")=0);
}
