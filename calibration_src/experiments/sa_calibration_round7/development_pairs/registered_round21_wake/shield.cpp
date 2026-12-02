#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_lagavulin_wake_control,m){
    m.def("cover_damage",[](env::Env &e,int step,int hp,int block,int amount){
        if(!e.inBattle || e.done() || e.steps!=step || e.bc.monsters.monsterCount!=1 || amount<=0)return false;
        auto &r=e.bc.monsters.arr[0];
        if(r.id!=MonsterId::LAGAVULIN || !r.isAlive() || r.idx!=0 || r.curHp!=hp || r.block!=block ||
           !r.hasStatus<MS::ASLEEP>() || r.getStatus<MS::METALLICIZE>()!=8)return false;
        r.block+=amount;return true;
    });
}
