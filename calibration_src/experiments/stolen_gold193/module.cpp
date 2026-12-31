#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

// The isolated module links a copy of the normal engine whose reward enumeration includes the gold index.
PYBIND11_MODULE(_indexed_gold_reward, module) {
    module.def("claim", [](Env &env, int step, int index, int first, int second) {
        const auto &game = env.gc;
        const auto &rewards = game.info.rewardsContainer;
        if (env.steps != step || env.inBattle || env.done() || game.cc != CharacterClass::SILENT ||
            game.ascension != 20 || game.curRoom != Room::MONSTER || game.screenState != ScreenState::REWARDS ||
            rewards.goldRewardCount != 2 || index < 0 || index > 1 || first <= 0 || second <= 0 ||
            first != rewards.gold[0] || second != rewards.gold[1]) {
            throw std::invalid_argument("Gold amounts or original reward frame changed");
        }
        const auto selected = env.choiceAction(index);
        if (selected.getRewardsActionType() != search::GameAction::RewardsActionType::GOLD ||
            selected.getIdx1() != index || !env.isValid(ACT_CHOOSE + index)) {
            throw std::invalid_argument("Gold action failed the physical row binding");
        }
        return env.step(ACT_CHOOSE + index);
    });
}
