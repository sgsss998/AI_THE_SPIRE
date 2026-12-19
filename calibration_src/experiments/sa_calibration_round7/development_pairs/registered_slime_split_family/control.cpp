#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;

PYBIND11_MODULE(_observed_split_control, m) {
    m.def("set_control_hp", [](const env::Env &original, env::Env &copy, int hp) {
        if (&original==&copy || !copy.inBattle || copy.done() || copy.bc.monsters.monsterCount!=1)
            throw std::invalid_argument("An independent single-boss branch is required");
        auto &boss=copy.bc.monsters.arr[0];
        if (boss.id!=MonsterId::SLIME_BOSS || boss.maxHp!=150 || boss.curHp!=78 ||
            boss.getStatus<MonsterStatus::POISON>()!=5 || boss.moveHistory[0]!=MMID::SLIME_BOSS_GOOP_SPRAY ||
            original.bc.monsters.arr[0].curHp!=78 || hp!=81)
            throw std::invalid_argument("Control differs from the captured 78 HP, 5 poison position");
        boss.curHp=hp;
    });
}
