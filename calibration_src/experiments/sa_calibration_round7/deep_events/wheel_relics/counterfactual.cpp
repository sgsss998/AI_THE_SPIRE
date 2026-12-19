// Test-only targeted comparator: permute the two existing uncommon relics before entering this retained event.
#include <algorithm>
#include <pybind11/pybind11.h>
#include "env/Env.h"
namespace py=pybind11;
PYBIND11_MODULE(_r7_wheel_test_pool,m) {
    m.def("move_to_front", [](sts::env::Env& env,int head,int desired) {
        auto& game=env.gc;auto& pool=game.uncommonRelicPool;
        if(env.inBattle || game.act!=2 || game.floorNum!=19 || game.seed!=7772465238672328358ULL || pool.empty()
           || static_cast<int>(pool.front())+1!=head || head==desired)throw std::invalid_argument("Unmatched retained wheel source");
        auto iter=std::find_if(pool.begin()+1,pool.end(),[desired](sts::RelicId item){return static_cast<int>(item)+1==desired;});
        if(iter==pool.end())throw std::invalid_argument("Absent test item");
        std::iter_swap(pool.begin(),iter);
    });
}
