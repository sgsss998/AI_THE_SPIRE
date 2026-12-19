#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_retired_turn_control,m) {
    m.def("clear_retired",[](env::Env &e,int turn,int step,int slot,int expected,int maximum) {
        if (!e.inBattle || e.done() || e.steps!=step || e.bc.turn!=turn || slot<0 || slot>=e.bc.monsters.monsterCount) return false;
        auto &m=e.bc.monsters.arr[slot];
        if (m.idx!=slot || int(m.id)!=expected || m.curHp>0 || m.maxHp!=maximum || m.block ||
            m.halfDead || m.isEscapingB || m.escapeNext || m.isAlive()) return false;
        m.resetAllStatusEffects();
        return true;
    });
}
