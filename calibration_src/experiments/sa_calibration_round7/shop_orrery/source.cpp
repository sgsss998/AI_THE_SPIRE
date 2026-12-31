#include <pybind11/pybind11.h>
#include "env/Env.h"
namespace py=pybind11;
using sts::env::Env;
PYBIND11_MODULE(_r7_orrery_stock,m){
    m.def("random_state",[](const Env& e){
        const auto& r=e.gc.cardRng;
        return py::make_tuple(r.seed0,r.seed1,r.counter,e.gc.cardRarityFactor);
    });
    m.def("claim_one_of_five",[](const py::object& owner,int group,int card){
        auto& live=owner.cast<Env&>();
        auto& source=live.gc.info.rewardsContainer;
        if(live.inBattle || live.done() || live.gc.screenState!=sts::ScreenState::REWARDS
           || live.gc.curRoom!=sts::Room::SHOP || !live.gc.hasRelic(sts::RelicId::ORRERY)
           || source.cardRewardCount!=5 || (source.relicCount || source.potionCount || source.goldRewardCount || source.sapphireKey || source.emeraldKey) || group<0 || group>=5 || card<0 || card>=3)
            throw std::invalid_argument("Changed Orrery groups");
        for(int i=0;i<5;++i) if(source.cardRewards[i].size()!=3)
            throw std::invalid_argument("Expected three physical cards per group");
        // The old native eraser shifts through the old count, touching a sixth
        // fixed-array slot at count five. Run its normal card claim on a clone
        // with only this group, then copy back the other four in original order.
        py::object trial=owner.attr("clone")();
        auto& next=trial.cast<Env&>();
        auto& r=next.gc.info.rewardsContainer;
        r.cardRewards[0]=source.cardRewards[group];
        r.cardRewardCount=1;
        if(!trial.attr("step")(81+card).cast<bool>() || next.steps!=live.steps+1 ||
           r.cardRewardCount!=0 || next.gc.screenState!=sts::ScreenState::REWARDS)
            throw std::runtime_error("Card claim did not settle");
        for(int i=0;i<5;++i) if(i!=group) r.cardRewards[r.cardRewardCount++]=source.cardRewards[i];
        live.gc=next.gc;
        live.steps=next.steps;
    });
    m.def("retain_merchant",[](Env& e){
        auto& g=e.gc;
        if(e.inBattle || e.done() || g.curRoom!=sts::Room::SHOP || g.screenState!=sts::ScreenState::REWARDS
            || !g.hasRelic(sts::RelicId::ORRERY) || g.info.rewardsContainer.cardRewardCount!=5)
            throw std::invalid_argument("Expected five just-bought Orrery rewards");
        // Returning from the original labelled panel exposes the same shop room.
        g.regainControlAction=[](sts::GameContext& game){
            game.screenState=sts::ScreenState::SHOP_ROOM;
            game.regainControlAction=[](sts::GameContext& again){again.screenState=sts::ScreenState::MAP_SCREEN;};
        };
    });
}
