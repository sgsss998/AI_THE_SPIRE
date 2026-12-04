#include <pybind11/pybind11.h>
#include "env/Env.h"
using sts::env::Env;
PYBIND11_MODULE(_r7_store_cauldron,m) {
    m.def("retain_merchant",[](Env& e) {
        auto& g=e.gc;
        const auto& r=g.info.rewardsContainer;
        if(e.done() || e.inBattle || g.curRoom!=sts::Room::SHOP || g.screenState!=sts::ScreenState::REWARDS
           || !g.hasRelic(sts::RelicId::CAULDRON) || r.potionCount!=5 || r.cardRewardCount || r.goldRewardCount || r.relicCount
           || r.sapphireKey || r.emeraldKey)throw std::invalid_argument("Expected five freshly bought potions");
        g.regainControlAction=[](sts::GameContext& game) {
            game.screenState=sts::ScreenState::SHOP_ROOM;
            game.regainControlAction=[](sts::GameContext& next){next.screenState=sts::ScreenState::MAP_SCREEN;};
        };
    });
}
