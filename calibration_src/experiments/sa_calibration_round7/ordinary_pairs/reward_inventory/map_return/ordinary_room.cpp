#include <stdexcept>
#include <vector>

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "env/Env.h"

namespace {
using sts::Room;
using sts::ScreenState;
using sts::env::Env;

std::vector<int> inventory(const Env& env) {
    const auto& game = env.gc;
    const auto& reward = game.info.rewardsContainer;
    if (env.inBattle || env.done() || game.curRoom != Room::MONSTER
        || game.act != 1 || game.curMapNodeY < 0 || game.curMapNodeY >= 14
        || reward.goldRewardCount < 0 || reward.goldRewardCount > 1
        || reward.cardRewardCount < 0 || reward.cardRewardCount > 1
        || reward.potionCount < 0 || reward.potionCount > 1
        || reward.relicCount || reward.emeraldKey || reward.sapphireKey
        || !reward.getTotalCount()) {
        return {};
    }
    std::vector<int> key = {game.floorNum, game.curMapNodeX, game.curMapNodeY,
                            reward.goldRewardCount, reward.cardRewardCount, reward.potionCount};
    if (reward.goldRewardCount) {
        key.push_back(reward.gold[0]);
    }
    if (reward.potionCount) {
        key.push_back(static_cast<int>(reward.potions[0]));
    }
    if (reward.cardRewardCount) {
        const auto& cards = reward.cardRewards[0];
        if (cards.size() != 3) {
            return {};
        }
        for (const auto& card : cards) {
            key.push_back(static_cast<int>(card.id));
            key.push_back(card.upgraded);
        }
    }
    return key;
}
}  // namespace

PYBIND11_MODULE(_r7_ordinary_reward_map, module) {
    module.def("inventory", inventory);
    module.def("reopen", [](Env& env, int step, const std::vector<int>& expected) {
        if (expected.empty() || env.steps != step || env.gc.screenState != ScreenState::MAP_SCREEN
            || inventory(env) != expected || env.gc.regainControlAction != nullptr) {
            throw std::invalid_argument("The ordinary pending reward or map changed");
        }
        env.gc.screenState = ScreenState::REWARDS;
        env.gc.regainControlAction = [](sts::GameContext& game) {
            game.screenState = ScreenState::MAP_SCREEN;
            game.regainControlAction = nullptr;
        };
        ++env.steps;
    });
}
