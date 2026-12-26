#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;

static std::array<std::array<int,4>,5> read_moves(const env::Env &game,int steps) {
    std::array<std::array<int,4>,5> slots{};
    if (steps!=game.steps) throw std::invalid_argument("Expired enemy move");
    if (game.done() || !game.inBattle) return slots;
    const auto& battle=game.bc;
    if (!battle.player.hasRelic<RelicId::RUNIC_DOME>()) return slots;
    for (int i=0;i<battle.monsters.monsterCount && i<5;++i) {
        const auto& m=battle.monsters.arr[i];
        if (m.id==MonsterId::INVALID || m.isDeadOrEscaped() || m.halfDead) continue;
        slots[i]={int(m.id)+1,m.curHp,m.maxHp,int(m.moveHistory[0])};
    }
    return slots;
}

PYBIND11_MODULE(_r7_dome_moves,m) {
    m.def("read",&read_moves);
    m.attr("split")=int(MMID::SLIME_BOSS_SPLIT);
}
