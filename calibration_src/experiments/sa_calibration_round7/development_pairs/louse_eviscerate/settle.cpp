#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_louse_block, m) {
    m.def("settle", [](env::Env &game, int target, int stacks, int expectedMax) {
        if (!game.inBattle || target < 0 || target >= game.bc.monsters.monsterCount ||
            game.bc.monsters.monstersAlive != 1 || game.bc.monsters.monsterCount != 2 || stacks <= 0) return false;
        auto &victim = game.bc.monsters.arr[target];
        const auto &other = game.bc.monsters.arr[1-target];
        if (victim.id != MonsterId::RED_LOUSE || other.id != MonsterId::RED_LOUSE ||
            victim.idx != target || !other.isAlive() || victim.isAlive() || victim.curHp != 0 ||
            victim.maxHp != expectedMax || victim.hasStatus<MonsterStatus::CURL_UP>() || victim.block != stacks)
            return false;
        victim.block = 0;
        return true;
    });
}
