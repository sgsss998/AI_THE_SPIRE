#include <array>
#include <vector>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;

// Return real physical positions for the two-hit attack only. This does not advance combat.
static std::vector<std::array<int, 4>> chompers(const env::Env &game, int expected_step) {
    if (game.steps != expected_step) throw std::invalid_argument("Stale Darkling intent observation");
    std::vector<std::array<int, 4>> found;
    if (!game.inBattle || game.done()) return found;
    const auto &group = game.bc.monsters;
    for (int i = 0; i < group.monsterCount; ++i) {
        const auto &m = group.arr[i];
        if (m.id != MonsterId::DARKLING || m.moveHistory[0] != MMID::DARKLING_CHOMP || m.halfDead || m.isDeadOrEscaped()) continue;
        found.push_back({i, int(m.id) + 1, m.curHp, m.maxHp});
    }
    return found;
}

PYBIND11_MODULE(_r7_natural_darkling_chomp, m) { m.def("read", &chompers); }
