#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_seven_belt_fixture,m) {
    m.def("give",[](env::Env &e,int step) {
        if (!e.inBattle || e.steps!=step || e.bc.monsters.monsterCount!=4) throw std::invalid_argument("Wrong checkpoint");
        auto &b=e.bc;
        for (int i=0;i<b.potionCapacity;++i) {
            if (b.potions[i]!=Potion::EMPTY_POTION_SLOT) continue;
            b.potions[i]=Potion::FIRE_POTION;++b.potionCount;return i;
        }
        throw std::invalid_argument("No empty belt slot");
    });
}
