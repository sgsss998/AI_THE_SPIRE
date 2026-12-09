#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_choke_four_hp,m) {
    m.def("raise_hp", [](const env::Env &source,env::Env &copy){
        if (&source==&copy || !copy.inBattle || copy.bc.monsters.monsterCount!=2)throw std::invalid_argument("Independent two-monster control required");
        auto &target=copy.bc.monsters.arr[1];
        if (target.id!=MonsterId::RED_LOUSE || target.idx!=1 || target.curHp!=2 || target.block!=12 || target.getStatus<MonsterStatus::CHOKED>()!=3)
            throw std::invalid_argument("Registered threshold differs");
        target.curHp=4;
    });
}
