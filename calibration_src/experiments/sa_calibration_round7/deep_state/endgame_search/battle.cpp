#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include "sim/search/BattleScumSearcher2.h"
#include "../natural/beam.hpp"
using namespace sts;
namespace py=pybind11;

static uint64_t scramble(uint64_t x){
    x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;x=(x^(x>>27))*0x94d049bb133111ebULL;return x^(x>>31);
}
static double pref(int selector,int index,double lo,double hi){
    return lo+(hi-lo)*(scramble(29+selector*5197ULL+index*1031ULL)>>11)/9007199254740992.;
}
static double quality(const BattleContext& b,int variant,uint64_t hash){
    double burden=0,totalDamage=0,targets=0;
    for(int i=0;i<b.monsters.monsterCount;i++){
        const auto &m=b.monsters.arr[i];if(!m.isTargetable())continue;
        auto hit=m.getMoveBaseDamage(b);
        if(hit.damage>0)totalDamage+=m.calculateDamageToPlayer(b,hit.damage)*hit.attackCount;
        bool boss=m.id==MonsterId::THE_COLLECTOR||m.id==MonsterId::BRONZE_AUTOMATON||m.id==MonsterId::GIANT_HEAD;
        double turns=pref(variant,0,2,9),poison=std::max(0.0,m.poison*turns-.5*turns*(turns-1));
        double threat=boss?1.:pref(variant,1,0.,.64);
        burden+=threat*(std::max(0.,m.curHp-poison)+m.block*.25+m.strength*1.2);
        if(!boss)targets++;
    }
    const auto &p=b.player;
    double engine=p.getStatus<PlayerStatus::NOXIOUS_FUMES>()*pref(variant,2,8.,29.)
                  +p.getStatus<PlayerStatus::THOUSAND_CUTS>()*7.
                  +p.getStatus<PlayerStatus::AFTER_IMAGE>()*8.
                  +p.getStatus<PlayerStatus::ENVENOM>()*9.
                  +p.dexterity*3.+p.strength*3.;
    double incoming=std::max(0.,totalDamage-p.block);
    if(p.getStatus<PlayerStatus::INTANGIBLE>()>0)incoming=0;
    double health=pref(variant,3,.9,3.1)*p.curHp-pref(variant,4,.3,1.4)*incoming
                  +pref(variant,5,4.,24.)*p.getStatus<PlayerStatus::INTANGIBLE>();
    double noise=(scramble(hash^scramble(variant+1))>>11)/9007199254740992.;
    return health-burden+engine+pref(variant,6,0.,9.)*noise-.4*targets+p.energy*.18;
}
static std::vector<int> raw(const search::Action&a){
    switch(a.getActionType()){
        case search::ActionType::CARD:return {a.getSourceIdx()*5+a.getTargetIdx()};
        case search::ActionType::POTION:return {a.getTargetIdx()<0?75+a.getSourceIdx():50+5*a.getSourceIdx()+a.getTargetIdx()};
        case search::ActionType::END_TURN:return {80};
        case search::ActionType::SINGLE_CARD_SELECT:return {81+a.getSelectIdx()};
        case search::ActionType::MULTI_CARD_SELECT:{
            std::vector<int> out;for(int k:a.getSelectedIdxs())out.push_back(81+k);out.push_back(env::ACT_CONFIRM);return out;
        }
    }
    return {};
}
static py::dict choose(const env::Env& e,int width,int variant){
    if(!e.inBattle||width<4||width>1100)throw std::invalid_argument("Expected a live fight and width between 4 and 1100");
    search::BattleScumSearcher2 enumeration(e.bc);
    std::vector<Branch> roots;roots.push_back({std::make_unique<BattleContext>(e.bc),{},0,0});
    std::vector<search::Action> chosen;double best=-1e20;bool won=false;int reached=0;
    for(int turn=0;turn<32&&!roots.empty()&&!won;turn++){
        std::vector<Branch> future;
        for(int depth=0;depth<24&&!roots.empty();depth++){
            std::vector<Branch> current;
            for(const auto &root:roots){
                search::BattleScumSearcher2::Node menu;auto &before=*root.bc;
                if(before.inputState==InputState::CARD_SELECT&&(before.cardSelectInfo.cardSelectTask==CardSelectTask::SECRET_WEAPON||before.cardSelectInfo.cardSelectTask==CardSelectTask::SECRET_TECHNIQUE)){
                    for(auto&a:search::Action::enumerateCardSelectActions(before))if(a.isValidAction(before))menu.edges.push_back({a});
                }else enumeration.enumerateActionsForNode(menu,before);
                for(auto &edge:menu.edges){
                    auto copy=std::make_unique<BattleContext>(before);edge.action.execute(*copy);
                    auto line=root.line;line.push_back(edge.action);uint64_t h=position(*copy);double score=quality(*copy,variant,h);
                    if(copy->outcome!=Outcome::UNDECIDED){
                        if(copy->outcome==Outcome::PLAYER_VICTORY)score=1e8+copy->player.curHp;
                        if(score>best){best=score;chosen=line;reached=copy->turn;won=copy->outcome==Outcome::PLAYER_VICTORY;}
                        continue;
                    }
                    auto &bucket=copy->turn>before.turn?future:current;
                    bucket.push_back({std::move(copy),std::move(line),score,h});
                    if(bucket.size()>=size_t(width*3))trim(bucket,width);
                }
            }
            trim(current,width);roots=std::move(current);
        }
        trim(future,width);roots=std::move(future);
    }
    py::dict out;py::list path;BattleContext b=e.bc;
    for(auto &a:chosen){path.append(py::make_tuple(position(b),raw(a)));a.execute(b);}
    out["turn"]=reached;out["win"]=won;out["remaining"]=b.player.curHp;out["moves"]=path;
    std::vector<int> enemies;for(int i=0;i<b.monsters.monsterCount;i++)enemies.push_back(b.monsters.arr[i].curHp);out["enemies"]=enemies;
    return out;
}
PYBIND11_MODULE(_r7_endgame_search,m){
    m.def("plan",&choose);
    m.def("key",[](const env::Env&e){return position(e.bc);});
}
