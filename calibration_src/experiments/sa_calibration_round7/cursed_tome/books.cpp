#include <array>
#include <optional>
#include <stdexcept>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;

static const std::array<RelicId,3> books={RelicId::NECRONOMICON,RelicId::ENCHIRIDION,RelicId::NILRYS_CODEX};
struct Draw {
    std::uint64_t seed;
    int floor,step,owned;
    RelicId engineResult,originalResult;
    Random engineNext,originalNext;
};
static bool same(const Random& a,const Random& b){return a.counter==b.counter && a.seed0==b.seed0 && a.seed1==b.seed1;}
static std::vector<RelicId> available(int owned){
    std::vector<RelicId> list;
    for(int i=0;i<3;i++)if(!(owned&(1<<i)))list.push_back(books[i]);
    if(list.empty())list.push_back(RelicId::CIRCLET);
    return list;
}
static std::optional<Draw> prepare(const Env& e){
    const auto& g=e.gc;
    if(e.done()||e.inBattle||g.act!=2||g.ascension!=20||g.cc!=CharacterClass::SILENT||g.curRoom!=Room::EVENT
       ||g.screenState!=ScreenState::EVENT_SCREEN||g.curEvent!=Event::CURSED_TOME||g.info.eventData!=4)return {};
    int owned=0;for(int i=0;i<3;i++)if(g.hasRelic(books[i]))owned|=1<<i;
    auto eligible=available(owned);
    Draw d{g.seed,g.floorNum,int(e.steps),owned,RelicId::INVALID,RelicId::INVALID,g.miscRng,g.miscRng};
    d.engineResult=books[d.engineNext.random(2)];
    d.originalResult=eligible[d.originalNext.random(int(eligible.size())-1)];
    return d;
}
static bool settle(Env& e,const Draw& d){
    auto& g=e.gc;
    if(e.done()||e.inBattle||g.screenState!=ScreenState::REWARDS||g.curRoom!=Room::EVENT)return false;
    auto& r=g.info.rewardsContainer;
    if(g.seed!=d.seed||g.floorNum!=d.floor||e.steps!=d.step+1||r.goldRewardCount||r.potionCount||r.cardRewardCount||r.sapphireKey||r.emeraldKey||r.relicCount!=1||
       r.relics[0]!=d.engineResult||!same(g.miscRng,d.engineNext))throw std::runtime_error("Unbound Cursed Tome draw");
    r.relics[0]=d.originalResult;g.miscRng=d.originalNext;
    return true;
}
PYBIND11_MODULE(_r7_tome_books,m){
    pybind11::class_<Draw>(m,"Draw").def_readonly("step",&Draw::step)
      .def_property_readonly("book",[](const Draw& d){return int(d.originalResult)+1;});
    m.def("circlets",[](const Env& e){
        if(!e.gc.hasRelic(RelicId::CIRCLET))return 0;
        return std::max(1,e.gc.relics.getRelicValue(RelicId::CIRCLET));
    });
    m.def("set_circlets",[](Env& e,int prior,int steps){
        const auto& g=e.gc;
        if(e.steps!=steps||e.inBattle||e.done()||g.curRoom!=Room::EVENT||g.screenState!=ScreenState::REWARDS||
           g.info.rewardsContainer.relicCount!=0||!g.hasRelic(RelicId::CIRCLET)||prior<0||
           std::max(1,g.relics.getRelicValue(RelicId::CIRCLET))!=std::max(1,prior))throw std::invalid_argument("Unbound Circlet claim");
        e.gc.relics.getRelicValueRef(RelicId::CIRCLET)=prior+1;
    });
    m.def("prepare",&prepare);m.def("settle",&settle);
    m.def("compare",[](std::uint64_t seed,int counter,int held){
        auto a=available(held);Random rng(seed,counter);auto id=a[rng.random(int(a.size())-1)];
        int counterAfter=rng.counter;int nextDraw=rng.random(999);
        return std::make_tuple(int(id)+1,counterAfter,nextDraw);
    });
}
