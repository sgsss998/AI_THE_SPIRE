#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

PYBIND11_MODULE(_r7_recovered_second_act, module) {
    // A development-only counterfactual. The runtime never imports this mutator.
    module.def("give_pockets", [](Env &env, int step, std::array<int,2> amounts) {
        auto &group=env.bc.monsters;
        if (!env.inBattle || env.steps!=step || env.gc.act!=2 || group.monsterCount!=2 ||
            group.arr[0].id!=MonsterId::LOOTER || group.arr[1].id!=MonsterId::MUGGER ||
            group.arr[0].miscInfo!=40 || group.arr[1].miscInfo!=40 ||
            amounts[0]<0 || amounts[1]<0 || amounts[0]+amounts[1]!=80)
            throw std::invalid_argument("The registered two actual pockets are required");
        for (int slot=0; slot<2; ++slot) group.arr[slot].miscInfo=amounts[slot];
    });
}
