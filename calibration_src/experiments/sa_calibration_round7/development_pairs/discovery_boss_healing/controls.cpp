#include <pybind11/pybind11.h>
#include "env/Env.h"
#include "combat/Actions.h"
using namespace sts;
using namespace sts::env;
PYBIND11_MODULE(_r7_discovery_queue_negatives,module) {
    module.def("replace", [](Env &copy,int value) {
        auto &q=copy.bc.actionQueue;
        if(q.size!=1)throw std::invalid_argument("Expected the private copy of a pending effect");
        auto action=value>0?Actions::HealPlayer(value):Actions::GainBlock(-value);
        q.arr[q.front]=action.actFunc;q.bits[q.front]=action.clearOnCombatVictory;
    });
}
