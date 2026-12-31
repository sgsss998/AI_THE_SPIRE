#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_single_memory_energy_control,m){
    m.def("grant",[](env::Env &e,int step){
        auto &b=e.bc;
        if(!e.inBattle||e.done()||e.steps!=step||b.player.curHp!=42||b.player.energy!=1||
           b.monsters.monsterCount!=4||b.monsters.arr[3].id!=MonsterId::SNEAKY_GREMLIN||
           b.monsters.arr[3].curHp!=3)throw std::invalid_argument("Expected certified pre-lethal control");
        ++b.player.energy;
    });
}
