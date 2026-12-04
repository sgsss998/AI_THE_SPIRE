#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;

PYBIND11_MODULE(_r7_fourth_retail_battle,m){
    m.def("relevant",[](const Env &e){
        if (!e.inBattle || e.done() || e.gc.act!=4) return false;
        auto &mon=e.bc.monsters;
        return (mon.monsterCount==2 && mon.arr[0].id==MonsterId::SPIRE_SHIELD && mon.arr[1].id==MonsterId::SPIRE_SPEAR)
            || (mon.monsterCount==1 && mon.arr[0].id==MonsterId::CORRUPT_HEART);
    });
    m.def("step",[](Env& e,int a){return e.step(a);});
    m.def("copy",[](Env& dst,const Env& src){dst=src;});
}
