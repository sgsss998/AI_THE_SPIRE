#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include <stdexcept>

namespace py = pybind11;
using namespace sts;

static const Monster& guardian(const env::Env& game) {
    const auto& group = game.bc.monsters;
    if (group.monsterCount != 1 || group.arr[0].id != MonsterId::THE_GUARDIAN) {
        throw std::invalid_argument("Expected a lone Guardian");
    }
    return group.arr[0];
}

PYBIND11_MODULE(_r7_guardian_terminal_witness, module) {
    module.def("read", [](const env::Env& game) {
        const auto& battle = game.bc;
        const auto& monster = guardian(game);
        py::dict row, powers;
        if (monster.hasStatus<MS::MODE_SHIFT>()) powers["Mode Shift"] = monster.getStatus<MS::MODE_SHIFT>();
        if (monster.hasStatus<MS::SHARP_HIDE>()) powers["Sharp Hide"] = monster.getStatus<MS::SHARP_HIDE>();
        if (monster.hasStatus<MS::WEAK>()) powers["Weakened"] = monster.getStatus<MS::WEAK>();
        row["powers"] = powers;
        row["hp"] = battle.player.curHp;
        row["gold"] = battle.player.gold;
        row["block"] = battle.player.block;
        row["enemy_hp"] = monster.curHp;
        row["enemy_block"] = monster.block;
        row["move"] = monsterMoveStrings[int(monster.moveHistory[0])];
        row["last"] = monsterMoveStrings[int(monster.moveHistory[1])];
        row["turn"] = battle.turn;
        row["queue"] = battle.actionQueue.size;
        row["ai"] = py::make_tuple(uint64_t(battle.aiRng.seed0), uint64_t(battle.aiRng.seed1), battle.aiRng.counter);
        return row;
    });
    module.def("add_control_hp", [](env::Env& game) {
        const auto& monster = guardian(game);
        if (!game.inBattle || game.bc.player.curHp != 3 || game.bc.player.block != 6 || monster.curHp != 53 ||
            monster.moveHistory[0] != MMID::THE_GUARDIAN_TWIN_SLAM || monster.getStatus<MS::SHARP_HIDE>() != 4) {
            throw std::invalid_argument("Different Twin Slam control position");
        }
        game.bc.player.curHp += 4;
    });
}
