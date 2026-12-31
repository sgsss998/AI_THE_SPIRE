#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

namespace py = pybind11;
using namespace sts;
using sts::env::Env;
using Offers = std::vector<std::vector<std::pair<int, int>>>;

static Offers groups(const Env& env) {
    const auto& game = env.gc;
    const auto& gifts = game.info.rewardsContainer;
    if (env.inBattle || env.done() || game.curRoom != Room::SHOP ||
        !game.hasRelic(RelicId::ORRERY) || gifts.cardRewardCount < 0 || gifts.cardRewardCount > 5 ||
        gifts.goldRewardCount || gifts.potionCount || gifts.relicCount || gifts.sapphireKey || gifts.emeraldKey)
        throw std::invalid_argument("Orrery card stock changed");
    const int width = game.hasRelic(RelicId::BUSTED_CROWN) ? 1 : 3;
    Offers result;
    for (int j = 0; j < gifts.cardRewardCount; ++j) {
        const auto& offer = gifts.cardRewards[j];
        if (offer.size() != width) throw std::invalid_argument("Orrery bundle has unexpected width");
        result.emplace_back();
        for (int k = 0; k < width; ++k)
            result.back().emplace_back(int(offer[k].id) + 1, offer[k].getUpgraded());
    }
    return result;
}

PYBIND11_MODULE(_r7_registered_orrery_cards, m) {
    m.def("groups", &groups);
    m.def("flip", [](Env& env, int step, bool opening, const Offers& expected) {
        if (env.steps != step || groups(env) != expected ||
            env.gc.screenState != (opening ? ScreenState::REWARDS : ScreenState::MAP_SCREEN))
            throw std::invalid_argument("Orrery page or card identities changed");
        env.gc.screenState = opening ? ScreenState::MAP_SCREEN : ScreenState::REWARDS;
        ++env.steps;
    });
    m.def("claim", [](py::object owner, int step, int group, int card, const Offers& expected) {
        auto& env=owner.cast<Env&>();
        if (env.steps!=step || env.gc.screenState!=ScreenState::REWARDS || groups(env)!=expected ||
            group<0 || group>=int(expected.size()) || card<0 || card>=int(expected.at(group).size()))
            throw std::invalid_argument("Orrery card selection changed");
        // Settle the selected group alone using the public purchase implementation.
        // At the five-group limit the legacy eraser attempts to shift past its array.
        py::object copy=owner.attr("clone")();
        auto& trial=copy.cast<Env&>();
        auto& physical=trial.gc.info.rewardsContainer;
        const auto& initial=env.gc.info.rewardsContainer;
        physical.cardRewards[0]=initial.cardRewards[group];
        physical.cardRewardCount=1;
        if (!copy.attr("step")(81+card).cast<bool>() || trial.steps!=step+1 ||
            physical.cardRewardCount!=0 || trial.gc.screenState!=ScreenState::REWARDS)
            throw std::runtime_error("Orrery card failed to settle");
        for (int j=0; j<int(expected.size()); ++j)
            if (j!=group) physical.cardRewards[physical.cardRewardCount++]=initial.cardRewards[j];
        env.gc=trial.gc;
        env.steps=trial.steps;
    });
}
