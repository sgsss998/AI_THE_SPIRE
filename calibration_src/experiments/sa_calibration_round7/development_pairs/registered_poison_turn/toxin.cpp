#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_turn_toxin_control,m) {
  m.def("without_poison",[](env::Env &e,int step,int slot,int hp,int amount){
    if(!e.inBattle || e.done() || e.steps!=step || slot<0 || slot>=e.bc.monsters.monsterCount) return false;
    auto &r=e.bc.monsters.arr[slot];
    if(r.id!=MonsterId::SPIKER || !r.isAlive() || r.idx!=slot || r.curHp!=hp || hp<=0 ||
          r.halfDead || !r.hasStatus<MS::POISON>() || r.getStatus<MS::POISON>()!=amount || amount<hp) return false;
    r.removeStatus<MS::POISON>();return true;
  });
}
