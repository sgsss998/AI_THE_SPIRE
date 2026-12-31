#include <pybind11/pybind11.h>
#include "env/Env.h"

PYBIND11_MODULE(_r7_guardian_bash_control, module) {
    module.def("vulnerable", [](const sts::env::Env& env) {
        const auto& enemy = env.bc.monsters.arr[0];
        if (env.bc.monsters.monsterCount != 1 || enemy.id != sts::MonsterId::THE_GUARDIAN) {
            throw std::invalid_argument("Expected one Guardian");
        }
        return enemy.getStatus<sts::MS::VULNERABLE>();
    });
    module.def("survive", [](sts::env::Env& env) {
        const auto& enemy = env.bc.monsters.arr[0];
        if (!env.inBattle || env.bc.monsters.monsterCount != 1 || enemy.id != sts::MonsterId::THE_GUARDIAN ||
            env.bc.player.curHp != 13 || env.bc.player.block != 20 || enemy.curHp != 119 ||
            enemy.moveHistory[0] != sts::MMID::THE_GUARDIAN_FIERCE_BASH ||
            enemy.getStatus<sts::MS::MODE_SHIFT>() != 11 || enemy.getStatus<sts::MS::VULNERABLE>() != 92) {
            throw std::invalid_argument("Different Fierce Bash control position");
        }
        env.bc.player.curHp += 4;
    });
}
