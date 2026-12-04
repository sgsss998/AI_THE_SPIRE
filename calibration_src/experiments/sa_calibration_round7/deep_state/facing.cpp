#include <stdexcept>
#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;

PYBIND11_MODULE(_r7_spire_facing,module) {
    module.def("read",[](const env::Env &e,int step){
        if(e.steps!=step || e.done() || !e.inBattle || e.bc.monsters.monsterCount!=2 ||
                e.bc.monsters.arr[0].id!=MonsterId::SPIRE_SHIELD || e.bc.monsters.arr[1].id!=MonsterId::SPIRE_SPEAR)
            throw std::invalid_argument("Expected the same live Shield and Spear battle");
        if(!e.bc.player.hasStatus<PlayerStatus::SURROUNDED>() || e.bc.monsters.arr[0].isDeadOrEscaped()
                || e.bc.monsters.arr[1].isDeadOrEscaped())return 0;
        const int slot=e.bc.player.lastTargetedMonster;
        if(slot!=0 && slot!=1)throw std::invalid_argument("Invalid target of the surrounded player");
        return 1+slot;
    });
}
