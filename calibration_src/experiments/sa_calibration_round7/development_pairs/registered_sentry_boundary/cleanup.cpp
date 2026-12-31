#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;

PYBIND11_MODULE(_verified_dead_poison, module) {
    module.def("clear_dead_poison", [](env::Env &game, int slot, int kind, int maxHp, int stacks) {
        if (!game.inBattle || game.done() || slot < 0 || slot >= game.bc.monsters.monsterCount || stacks < 1) {
            return false;
        }
        auto &actor = game.bc.monsters.arr[slot];
        if ((actor.id != MonsterId::SENTRY && actor.id != MonsterId::DAGGER) ||
            actor.idx != slot || static_cast<int>(actor.id) + 1 != kind || actor.maxHp != maxHp ||
            actor.curHp != 0 || actor.halfDead || actor.isEscaping() || actor.doesEscapeNext() ||
            actor.isAlive() || !actor.isDeadOrEscaped() ||
            !actor.hasStatus<MonsterStatus::POISON>() || actor.getStatus<MonsterStatus::POISON>() != stacks) {
            return false;
        }
        actor.removeStatus<MonsterStatus::POISON>();
        return true;
    });
}
