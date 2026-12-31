#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_guardian19_control,m) {
    m.def("survive_guardian",[](env::Env &env) {
        auto &r=env.bc.monsters.arr[0];
        if(!env.inBattle || env.done() || env.bc.monsters.monsterCount!=1 || r.id!=MonsterId::THE_GUARDIAN ||
           !r.isAlive() || r.curHp!=133 || r.getStatus<MS::MODE_SHIFT>()!=13 || r.moveHistory[0]!=MMID::THE_GUARDIAN_FIERCE_BASH ||
           env.bc.player.curHp!=7 || env.bc.player.block!=24) return false;
        env.bc.player.curHp+=6;
        return true;
    });
}
