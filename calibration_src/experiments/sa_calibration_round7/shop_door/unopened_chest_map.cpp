#include <cstdint>
#include <stdexcept>
#include <vector>

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "env/Env.h"

namespace {
using sts::Room;
using sts::ScreenState;
using sts::env::Env;

std::vector<int64_t> chestKey(const Env& env) {
    const auto& game = env.gc;
    if (env.inBattle || env.done() || game.curRoom != Room::TREASURE
        || game.curMapNodeY < 0 || game.curMapNodeY >= 14
        || (game.screenState != ScreenState::TREASURE_ROOM && game.screenState != ScreenState::MAP_SCREEN)
        || game.regainControlAction == nullptr) {
        return {};
    }
    return {game.act, game.floorNum, game.curMapNodeX, game.curMapNodeY,
            static_cast<int>(game.info.chestSize), static_cast<int>(game.info.tier), game.info.haveGold,
            game.treasureRng.counter, game.relicRng.counter};
}
} // namespace

PYBIND11_MODULE(_r7_unopened_chest_map, module) {
    module.def("chest_key", chestKey);
    module.def("reopen", [](Env& env, int step, const std::vector<int64_t>& expected) {
        if (expected.empty() || env.steps != step || env.gc.screenState != ScreenState::MAP_SCREEN
            || chestKey(env) != expected) {
            throw std::invalid_argument("The map no longer belongs to this unopened chest");
        }
        env.gc.screenState = ScreenState::TREASURE_ROOM;
        ++env.steps;
    });
}
