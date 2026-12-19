#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_last_purse, module) {
    module.def("read", [](const env::Env &e, int step) {
        if (e.inBattle || step != e.steps) throw std::invalid_argument("Expected settled battle");
        std::vector<std::pair<int,int>> purses;
        for (int i=0; i<e.bc.monsters.monsterCount; ++i) {
            const auto &m=e.bc.monsters.arr[i];
            purses.emplace_back(int(m.id)+1, (m.id==MonsterId::LOOTER || m.id==MonsterId::MUGGER) ? m.miscInfo : 0);
        }
        return std::make_pair(e.gc.info.stolenGold,purses);
    });
}
