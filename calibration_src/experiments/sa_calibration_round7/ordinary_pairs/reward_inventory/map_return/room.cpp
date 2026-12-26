#include <vector>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;
using sts::env::Env;

static std::vector<int> bottles(const Env& env) {
    const auto& game=env.gc;
    if (env.inBattle || env.done() || game.curRoom!=Room::SHOP || !game.hasRelic(RelicId::CAULDRON))
        throw std::invalid_argument("Not an active Cauldron shop");
    const auto& r=game.info.rewardsContainer;
    if (r.goldRewardCount || r.cardRewardCount || r.relicCount || r.sapphireKey || r.emeraldKey || r.potionCount<0 || r.potionCount>5)
        throw std::invalid_argument("Unverified Cauldron reward layout");
    std::vector<int> ids;
    for (int i=0;i<r.potionCount;i++) ids.push_back(int(r.potions[i])+1);
    return ids;
}

PYBIND11_MODULE(_r7_return_to_cauldron,m) {
    m.def("bottles", &bottles);
    m.def("flip",[](Env& e,int step,bool open,const std::vector<int>& expected){
        const auto source=open?ScreenState::REWARDS:ScreenState::MAP_SCREEN;
        if (e.steps!=step || e.gc.screenState!=source || bottles(e)!=expected)
            throw std::invalid_argument("The current room, page or unclaimed potions changed");
        e.gc.screenState=open?ScreenState::MAP_SCREEN:ScreenState::REWARDS;
        ++e.steps;
    });
}
